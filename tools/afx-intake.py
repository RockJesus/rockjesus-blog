#!/usr/bin/env python3
"""把用户上报的「设备描述符包」变成能直接并进代码的三样东西：判定、PROFILES 行、mock 用例。

用户侧的操作在 https://rockjesus.cn/alienfx-deck/ 的设备卡里：点「上报我的设备」，
控制台会生成 afx.device-report/1 的 JSON 并开好一个 GitHub 工单。

这里负责处理那份 JSON（工单正文整段贴进来也行，会自动抓 ```json 代码块）：

    python3 tools/afx-intake.py report.json                 # 判定 + 建议
    python3 tools/afx-intake.py report.json --profiles      # 外加可粘贴的 PROFILES 行
    python3 tools/afx-intake.py report.json --cases out.json  # 导出 mock 用例
    python3 tools/afx-intake.py report.json --run           # 直接拿这些用例跑一遍 mock 回归

判定逻辑与 source/alienfx/app.js 的 detectKind() 保持一致；如果两边说的不一样，
说明页面上那份是旧版本，先刷新再让用户重报。
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
APP_JS = os.path.join(ROOT, "source", "alienfx", "app.js")

KIND_LABEL = {
    "builtin": "APIv3 · 12B Output",
    "v2": "APIv2 · 9B Output",
    "mouse5a": "AW558 · 0x5A 鼠标族",
    "peri65": "APIv8 · 65B Report",
    "legacy34": "APIv4 · 34B Feature",
    "v5": "APIv5 · 64B Feature（Darfon）",
    "v6": "APIv6 · 65B Interrupt",
    "v7": "APIv7 · 65B Interrupt（Primax）",
    "monitor": "APIv9 · 192B 登录握手",
    "unknown": "协议未识别",
}

NEED_LEN = {"builtin": 12, "v2": 9, "legacy34": 34, "peri65": 65, "v6": 65, "v7": 65, "monitor": 192, "v5": 64}

CHALLENGE = [0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88,
             0x99, 0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0x0F, 0x00]


# ------------------------------------------------------------------ 输入

def load_report(path):
    text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    m = re.search(r"```json\s*(.*?)\s*```", text, re.S)
    raw = m.group(1) if m else text
    if "{" in raw and "}" in raw:
        raw = raw[raw.find("{"):raw.rfind("}") + 1]
    return json.loads(raw)


def load_profiles():
    """从 app.js 里读 PROFILES，避免两边各维护一份名单。"""
    src = open(APP_JS, encoding="utf-8").read()
    block = re.search(r"var PROFILES = \[(.*?)\];", src, re.S)
    out = {}
    if not block:
        return out
    for m in re.finditer(r"\{\s*vid:\s*0x([0-9a-fA-F]+),\s*pid:\s*0x([0-9a-fA-F]+),\s*name:\s*'([^']*)',\s*kind:\s*'([^']*)'",
                         block.group(1)):
        out[(int(m.group(1), 16), int(m.group(2), 16))] = (m.group(4), m.group(3))
    return out


# ------------------------------------------------------------------ 判定

def parse_usage(s):
    page, usage = s.split("/")
    return int(page, 16), int(usage, 16)


def parse_len(s):
    rid, n = s.split(":")
    return int(rid, 16), int(n.rstrip("B"))


def totals(dev, field):
    return [n for c in dev.get("collections", []) for _, n in (parse_len(x) for x in c.get(field, []))]


def has_consumer64(dev):
    for c in dev.get("collections", []):
        page, usage = parse_usage(c.get("u", "0x0000/0x00"))
        big = any(n >= 64 for n in [n for _, n in (parse_len(x) for x in c.get("out", []))] +
                  [n for _, n in (parse_len(x) for x in c.get("in", []))])
        if (page == 0x0C and usage == 0x01 and big) or (page == 0xFF00 and big):
            return True
    return False


def detect(dev, profiles):
    """照抄 app.js detectKind()，返回 (kind, 理由)。"""
    vid, pid = int(dev["vid"], 16), int(dev["pid"], 16)
    if (vid, pid) in profiles:
        return profiles[(vid, pid)][0], "PROFILES 命中"
    outs, feats = totals(dev, "out"), totals(dev, "feat")
    if vid == 0x0D62:
        return "v5", "Darfon VID 0D62"
    if vid == 0x187C:
        if pid == 0x0530:
            return "builtin", "187C:0530 档案"
        if pid == 0x100E:
            return "monitor", "187C:100E 档案"
        for n, k in ((9, "v2"), (12, "builtin"), (34, "legacy34"), (65, "v6")):
            if n in outs:
                return k, f"187C · 输出总长 {n}B"
        if 193 in outs or 193 in feats:
            return "monitor", "187C · 192B 报告"
    if vid == 0x0424 and pid != 0x274C:
        return "v6", "Microchip VID 0424"
    if vid == 0x0461:
        return "v7", "Primax VID 0461"
    if vid == 0x04F2:
        return "peri65", "Chicony VID 04F2"
    if vid == 0x04CA and pid == 0x00A5:
        return "mouse5a", "04CA:00A5 档案"
    if has_consumer64(dev):
        return "mouse5a", "000C/01 或 FF00 带 ≥64B 报告"
    if 34 in feats:
        return "legacy34", "feature 34B"
    if 64 in feats:
        return "v5", "feature 64B"
    if 65 in outs or 65 in feats:
        return "peri65", "65B 报告（兜底）"
    if 193 in outs or 193 in feats:
        return "monitor", "192B 报告（兜底）"
    if 12 in outs:
        return "builtin", "12B 输出（兜底）"
    return "unknown", "长度组合不匹配任何族"


def writable(dev, kind):
    outs, feats = totals(dev, "out"), totals(dev, "feat")
    if kind == "mouse5a":
        pages = [parse_usage(c.get("u", "0x0000/0x00")) for c in dev.get("collections", [])]
        return bool(outs) and (0x0C, 0x01) in pages
    need = NEED_LEN.get(kind, 64)
    return any(n >= need for n in outs + feats)


# ------------------------------------------------------------------ 用例

def to_cols(dev):
    cols = []
    for c in dev.get("collections", []):
        page, usage = parse_usage(c.get("u", "0x0000/0x00"))
        col = {"usagePage": page, "usage": usage}
        for field, key in (("out", "outputReports"), ("feat", "featureReports"), ("in", "inputReports")):
            reps = []
            for rid, total in (parse_len(x) for x in c.get(field, [])):
                if total <= 0:
                    continue
                reps.append({"reportId": rid, "items": [{"reportSize": 8, "reportCount": total - 1}]})
            col[key] = reps
        cols.append(col)
    return cols


def to_case(dev, kind, index):
    vid, pid = int(dev["vid"], 16), int(dev["pid"], 16)
    case = {
        "key": f"intake-{vid:04x}-{pid:04x}-{index}",
        "family": KIND_LABEL.get(kind, kind),
        "name": dev.get("name") or f"HID {dev['vid']}:{dev['pid']}",
        "vid": vid,
        "pid": pid,
        "cols": to_cols(dev),
        "expect_kind": kind,
        "expect_ctrl": writable(dev, kind),
        "note": "用户上报",
    }
    if kind == "monitor":
        case["challenge"] = CHALLENGE
    return case


def profile_line(dev, kind):
    vid, pid = int(dev["vid"], 16), int(dev["pid"], 16)
    name = (dev.get("name") or "Alienware HID").strip()[:48]
    tag = re.sub(r"^Alienware\s*", "", name)[:10] or name[:10]
    return ("    { vid: 0x%04x, pid: 0x%04x, name: '%s', kind: '%s', tag: '%s', state: '待验' },"
            % (vid, pid, name.replace("'", ""), kind, tag))


# ------------------------------------------------------------------ 主流程

def group_devices(report):
    seen, out = {}, []
    for d in report.get("devices", []):
        key = (d.get("vid"), d.get("pid"), d.get("name"))
        if key in seen:
            continue
        seen[key] = True
        out.append(d)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report", help="上报 JSON 文件；- 表示从 stdin 读")
    ap.add_argument("--profiles", action="store_true", help="打印可粘贴的 PROFILES 行")
    ap.add_argument("--cases", metavar="OUT", help="把 mock 用例写到指定文件")
    ap.add_argument("--run", action="store_true", help="生成用例并立刻跑一遍 tools/afx-mock-test.py")
    args = ap.parse_args()

    report = load_report(args.report)
    if report.get("schema") != "afx.device-report/1":
        print(f"! schema 是 {report.get('schema')!r}，按 afx.device-report/1 尽力解析")
    profiles = load_profiles()
    devices = group_devices(report)
    if not devices:
        sys.exit("包里没有 devices")

    print(f"上报时间 {report.get('at', '?')} · 平台 {report.get('platform', '?')} · 接口 {len(report.get('devices', []))} 条\n")

    cases, lines = [], []
    for i, d in enumerate(devices):
        kind, why = detect(d, profiles)
        wr = writable(d, kind)
        claimed = d.get("kind")
        flag = "" if claimed in (None, kind) else f"  (页面说 {claimed})"
        print(f'{d.get("vid")}:{d.get("pid")}  {d.get("name") or "—"}')
        print(f'  判族 {kind} · {KIND_LABEL.get(kind, "?")}{flag} · {why}')
        print(f'  可写 {"是" if wr else "否"} · 长度 out={totals(d, "out")} feat={totals(d, "feat")}')
        for c in d.get("collections", []):
            print(f'    {c.get("u")}: out {",".join(c.get("out") or ["—"])}'
                  f' / feat {",".join(c.get("feat") or ["—"])} / in {",".join(c.get("in") or ["—"])}')
        if (int(d["vid"], 16), int(d["pid"], 16)) in profiles:
            print("  → 档案已有，不用新增行；灯不动就是该族帧与这型号不符，去对协议不是加 PID")
        elif kind == "unknown":
            print("  → 不认识：要么补 PROFILES，要么按这组长度的语义新增一条分族规则")
        else:
            print("  → 长度规则已能认出来，补一行 PROFILES 只为显示名字与标签")
        print()
        if (int(d["vid"], 16), int(d["pid"], 16)) not in profiles:
            lines.append(profile_line(d, kind))
        cases.append(to_case(d, kind, i))

    if args.profiles:
        print("PROFILES 追加行（source/alienfx/app.js）:")
        print("\n".join(lines) if lines else "    （无新增 · 全部已建档）")
        print()

    if args.cases:
        with open(args.cases, "w", encoding="utf-8") as f:
            json.dump({"cases": cases}, f, ensure_ascii=False, indent=1)
        print(f"mock 用例已写到 {args.cases}（{len(cases)} 条）")

    if args.run:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump({"cases": cases}, tmp, ensure_ascii=False)
        tmp.close()
        print(f"\n跑 mock 回归：python3 tools/afx-mock-test.py --extra {tmp.name}\n")
        env = dict(os.environ, AFX_ONLY_EXTRA="1")
        rc = subprocess.call([sys.executable, os.path.join(HERE, "afx-mock-test.py"), "--extra", tmp.name], env=env)
        if rc != 0:
            print(f"! 回归退出码 {rc}")


if __name__ == "__main__":
    main()
