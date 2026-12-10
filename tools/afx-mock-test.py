"""AlienFX 全机型 / 全外设 Mock 测试

做法：用 Playwright 打开本地构建的 /alienfx-deck/ 页面，在页面脚本之前把
navigator.hid 换成一整套虚拟 HID 设备（描述符按真实设备族拼），然后走控制台
自己的「连接 → 识别 → 下发」链路，把 sendReport / sendFeatureReport 的字节
全部抓下来，逐族核对帧结构。

它验证的是：描述符识别、可写判定、帧生成与路由。
它不能验证：真实硬件是否接受这些帧（没有对应机器）。
"""
import json
import os
import urllib.parse
import subprocess
import sys
import time
import datetime

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.environ.get("AFX_SITE") or os.path.join(ROOT, "public")
PORT = int(os.environ.get("AFX_PORT") or 8092)
BASE = f"http://127.0.0.1:{PORT}"
OUT_DIR = os.environ.get("AFX_OUT") or HERE

# ---------------------------------------------------------------- 虚拟设备

def out(rid, n):
    return {"reportId": rid, "items": [{"reportSize": 8, "reportCount": n}]}


def feat(rid, n):
    return {"reportId": rid, "items": [{"reportSize": 8, "reportCount": n}]}


def inp(rid, n):
    return {"reportId": rid, "items": [{"reportSize": 8, "reportCount": n}]}


def col(page, usage, outs=None, feats=None, ins=None):
    c = {"usagePage": page >> 8, "usage": page & 0xFF}
    c["outputReports"] = outs or []
    c["featureReports"] = feats or []
    c["inputReports"] = ins or []
    return c


# usage 用 (page<<8|usage) 表达；这里直接用 page 0x0001/0x000c/0xff00 等
def coll(usage_page, usage, outs=None, feats=None, ins=None):
    return {"usagePage": usage_page, "usage": usage,
            "outputReports": outs or [], "featureReports": feats or [], "inputReports": ins or []}


CHALLENGE = [0x11, 0x22, 0x33, 0x44, 0x55, 0x66, 0x77, 0x88,
             0x99, 0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0x0f, 0x00]

CASES = [
    # 族, 展示名, VID, PID, 描述符集合, 说明
    {"key": "v3-17r4", "family": "APIv3 · 12B", "name": "Alienware 17 R4", "vid": 0x187C, "pid": 0x0530,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x02, 11)], ins=[inp(0x01, 11)])],
     "expect_kind": "builtin", "expect_ctrl": True, "note": "实机验证过"},

    {"key": "v2-9b", "family": "APIv2 · 9B", "name": "Alienware 13 R2（模拟 9B 输出）", "vid": 0x187C, "pid": 0x0521,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x02, 8)])],
     "expect_kind": "v2", "expect_ctrl": True, "note": "M11x/M14x/M15x/13R2/15R2/17R3 同族"},

    {"key": "v4-34b-g", "family": "APIv4 · 34B", "name": "Dell G 系列 LED 控制器", "vid": 0x187C, "pid": 0x0550,
     "cols": [coll(0xFF00, 0x0001, feats=[feat(0x00, 33)], outs=[out(0x00, 33)])],
     "expect_kind": "legacy34", "expect_ctrl": True, "note": "m15/m17/Aurora R10+/Dell G 同族"},

    {"key": "v4-34b-m15", "family": "APIv4 · 34B", "name": "Alienware m15（模拟 34B Feature）", "vid": 0x187C, "pid": 0x0A70,
     "cols": [coll(0xFF00, 0x0001, feats=[feat(0x00, 33)])],
     "expect_kind": "legacy34", "expect_ctrl": True, "note": "34B Feature 通道"},

    {"key": "v5-64b", "family": "APIv5 · 64B Feature", "name": "Darfon 逐键 RGB 键盘", "vid": 0x0D62, "pid": 0x2100,
     "cols": [coll(0xFF00, 0x0001, feats=[feat(0xCC, 63)])],
     "expect_kind": "v5", "expect_ctrl": True, "note": "报告 ID 0xCC"},

    {"key": "v6-65b", "family": "APIv6 · 65B", "name": "Microchip 显示器控制器（AW3420DW 族）", "vid": 0x0424, "pid": 0x2740,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 64)])],
     "expect_kind": "v6", "expect_ctrl": True, "note": "187C 65B / Microchip"},

    {"key": "v7-65b", "family": "APIv7 · 65B", "name": "AW610M 鼠标（Primax）", "vid": 0x0461, "pid": 0x4E20,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 64)])],
     "expect_kind": "v7", "expect_ctrl": True, "note": "Primax VID 0461"},

    {"key": "v8-aw510k", "family": "APIv8 · 65B", "name": "Alienware AW510K 键盘", "vid": 0x04F2, "pid": 0x1830,
     "cols": [coll(0x000C, 0x0001, outs=[out(0x00, 64)])],
     "expect_kind": "peri65", "expect_ctrl": True, "note": "Chicony VID 04F2"},

    {"key": "v8-aw410k", "family": "APIv8 · 65B", "name": "Alienware AW410K 键盘", "vid": 0x04F2, "pid": 0x1968,
     "cols": [coll(0x000C, 0x0001, outs=[out(0x00, 64)])],
     "expect_kind": "peri65", "expect_ctrl": True, "note": "同一族另一型号"},

    {"key": "v9-aw3423dwf", "family": "APIv9 · 192B", "name": "Alienware AW3423DWF 显示器", "vid": 0x187C, "pid": 0x100E,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 192)], ins=[inp(0x00, 192)])],
     "expect_kind": "monitor", "expect_ctrl": True, "note": "登录握手 + 三区上色",
     "challenge": CHALLENGE},

    {"key": "mouse-aw558", "family": "AW558 · 0x5A", "name": "Alienware AW558 鼠标", "vid": 0x04CA, "pid": 0x00A5,
     "cols": [coll(0x000C, 0x0001, outs=[out(0x00, 8)])],
     "expect_kind": "mouse5a", "expect_ctrl": True, "note": "实机验证过，描述符只报 9B"},

    {"key": "unknown", "family": "未识别", "name": "未知 Alienware HID（32B 输出）", "vid": 0x1234, "pid": 0x5678,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 31)])],
     "expect_kind": "unknown", "expect_ctrl": False, "note": "应落到试控台"},
]

# AW558 多接口：同一只鼠标枚举成 3 条，只有 000C/01 可写
MULTI = {
    "key": "mouse-multi", "family": "AW558 · 多接口", "name": "Alienware AW558（3 条接口）",
    "expect_kind": "mouse5a", "expect_ctrl": True, "note": "pickBest 应选 000C/01",
    "multi": [
        {"vid": 0x04CA, "pid": 0x00A5, "name": "AW558 鼠标", "cols": [coll(0x0001, 0x0002, ins=[inp(0x00, 8)])]},
        {"vid": 0x04CA, "pid": 0x00A5, "name": "AW558 键盘", "cols": [coll(0x0001, 0x0006, ins=[inp(0x00, 8)])]},
        {"vid": 0x04CA, "pid": 0x00A5, "name": "AW558 灯控", "cols": [coll(0x000C, 0x0001, outs=[out(0x00, 8)])]},
    ],
}

EXTRA = [
    # 枚举过滤器：按「连接设备」的 vendor 过滤链路，看哪些族能被选择框带出来
    {"key": "vendor-v3", "family": "过滤器 · 187C", "name": "17 R4（vendor 过滤）", "vid": 0x187C, "pid": 0x0530,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x02, 11)], ins=[inp(0x01, 11)])],
     "expect_kind": "builtin", "expect_ctrl": True, "note": "", "mode": "vendor"},
    {"key": "vendor-v6", "family": "过滤器 · 0424", "name": "Microchip 65B（vendor 过滤）", "vid": 0x0424, "pid": 0x2740,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 64)])],
     "expect_kind": "v6", "expect_ctrl": True, "note": "", "mode": "vendor"},
    {"key": "vendor-v7", "family": "过滤器 · 0461", "name": "Primax 65B（vendor 过滤）", "vid": 0x0461, "pid": 0x4E20,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 64)])],
     "expect_kind": "v7", "expect_ctrl": True, "note": "", "mode": "vendor"},
    {"key": "vendor-unknown", "family": "过滤器 · 未知 VID", "name": "未知 HID（vendor 过滤）", "vid": 0x1234, "pid": 0x5678,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 31)])],
     "expect_kind": "unknown", "expect_ctrl": False, "note": "应被过滤器挡掉", "mode": "vendor"},
    # 手动指定协议族：只读接口换族后是否重新判定可写
    {"key": "force-v2", "family": "试控台 · 指定族", "name": "未知 32B → 手动指定 APIv2", "vid": 0x187C, "pid": 0x0B0B,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x02, 31)])],
     "expect_kind": "unknown", "expect_ctrl": False, "note": "", "force": "v2"},
    # 试控台手工下发（未识别设备唯一出路）
    {"key": "probe-unknown", "family": "试控台 · 手发帧", "name": "未知 HID → 手工发 7B 帧", "vid": 0x1234, "pid": 0x5678,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 31)])],
     "expect_kind": "unknown", "expect_ctrl": False, "note": "",
     "probe": "07 5A 03 01 00 F0 F0"},
    # 显示器不靠 PID：任何 187C + 192B 输出都应认成显示器族（覆盖 AW2521H/AW2721D/AW3821DW 等）
    {"key": "mon-generic", "family": "APIv9 · 非档案 PID", "name": "187C 192B 显示器（AW2721D 类）", "vid": 0x187C, "pid": 0x0A50,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 192)], ins=[inp(0x00, 192)])],
     "expect_kind": "monitor", "expect_ctrl": True, "note": "档案外 PID 走长度识别", "challenge": CHALLENGE},
    # 187C 65B：长度识别到 v6
    {"key": "v6-187c", "family": "APIv6 · 非档案 PID", "name": "187C 65B 中断口（型号未知）", "vid": 0x187C, "pid": 0x0C0C,
     "cols": [coll(0xFF00, 0x0001, outs=[out(0x00, 64)])],
     "expect_kind": "v6", "expect_ctrl": True, "note": ""},
    # macOS 上键盘集合打不开：多接口里一条 open 失败，应仍落到可写的 0xFF00
    {"key": "laptop-multi", "family": "多接口 · 一条打不开", "name": "17 R4（键盘集合 open 失败）", "vid": 0x187C, "pid": 0x0530,
     "expect_kind": "builtin", "expect_ctrl": True, "note": "open 失败要能跳过",
     "multi": [
         {"vid": 0x187C, "pid": 0x0530, "name": "17 R4 键盘", "failOpen": True,
          "cols": [coll(0x0001, 0x0006, ins=[inp(0x00, 8)])]},
         {"vid": 0x187C, "pid": 0x0530, "name": "17 R4 灯控",
          "cols": [coll(0xFF00, 0x0001, outs=[out(0x02, 11)], ins=[inp(0x01, 11)])]},
     ]},
]

INIT_JS = r"""(function () {
  window.__mock = { frames: [], devices: [], source: '' };

  function toBytes(data) {
    if (data instanceof Uint8Array) return Array.from(data);
    if (data && data.buffer) return Array.from(new Uint8Array(data.buffer, data.byteOffset || 0, data.byteLength));
    return Array.from(data || []);
  }

  function mkDev(spec) {
    var listeners = { inputreport: [] };
    var dev = {
      vendorId: spec.vid,
      productId: spec.pid,
      productName: spec.name,
      collections: spec.cols,
      opened: false,
      __spec: spec,
      open: function () {
        if (spec.failOpen) return Promise.reject(new Error('Failed to open the device.'));
        dev.opened = true;
        return Promise.resolve();
      },
      close: function () { dev.opened = false; return Promise.resolve(); },
      sendReport: function (rid, data) {
        var b = toBytes(data);
        window.__mock.frames.push({ dev: spec.name, ch: 'out', rid: rid, bytes: b });
        if (spec.challenge && b[0] === 0x40 && b[1] === 0xe1 && b[2] === 0x01) {
          var resp = spec.challenge;
          setTimeout(function () {
            var dv = new DataView(new Uint8Array(resp).buffer);
            listeners.inputreport.slice().forEach(function (fn) {
              try { fn({ reportId: 0, data: dv }); } catch (e) {}
            });
          }, 6);
        }
        return Promise.resolve();
      },
      sendFeatureReport: function (rid, data) {
        var b = toBytes(data);
        window.__mock.frames.push({ dev: spec.name, ch: 'feat', rid: rid, bytes: b });
        return Promise.resolve();
      },
      receiveFeatureReport: function (rid) {
        if (spec.featureReply) return Promise.resolve(new DataView(new Uint8Array(spec.featureReply).buffer));
        return Promise.reject(new Error('feature report not supported'));
      },
      addEventListener: function (t, fn) {
        (listeners[t] = listeners[t] || []).push(fn);
      },
      removeEventListener: function (t, fn) {
        var a = listeners[t] || [];
        var i = a.indexOf(fn);
        if (i >= 0) a.splice(i, 1);
      }
    };
    return dev;
  }

  window.__mockSet = function (specs) {
    window.__mock.devices = specs.map(mkDev);
    window.__mock.frames.length = 0;
    return window.__mock.devices.length;
  };
  window.__mockFrames = function () { return window.__mock.frames; };

  function matches(dev, f) {
    if (f.vendorId !== undefined && dev.vendorId !== f.vendorId) return false;
    if (f.productId !== undefined && dev.productId !== f.productId) return false;
    if (f.usagePage !== undefined) {
      var ok = false;
      (dev.collections || []).forEach(function (c) {
        if (c.usagePage === f.usagePage && (f.usage === undefined || c.usage === f.usage)) ok = true;
      });
      if (!ok) return false;
    }
    return true;
  }

  var hid = {
    getDevices: function () { return Promise.resolve(window.__mock.devices.slice()); },
    requestDevice: function (opts) {
      var fs = (opts && opts.filters) || [];
      if (!fs.length) return Promise.resolve(window.__mock.devices.slice());
      var picked = window.__mock.devices.filter(function (d) {
        return fs.some(function (f) { return matches(d, f); });
      });
      return Promise.resolve(picked);
    },
    addEventListener: function () {},
    removeEventListener: function () {}
  };
  try {
    Object.defineProperty(navigator, 'hid', { get: function () { return hid; }, configurable: true });
  } catch (e) { navigator.hid = hid; }
})();
"""


def serve():
    return subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--directory", SITE],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_case(page, case):
    specs = case.get("multi") or [case]
    page.evaluate("(s) => window.__mockSet(s)", specs)
    page.evaluate("(m) => window.__afxPanelConnect(m)", case.get("mode", "all"))
    # 等状态栏从「未连接」变为结果；builtin 要重放 134 帧初始化
    try:
        page.wait_for_function(
            "() => { var t=document.getElementById('statusText'); return t && t.textContent && "
            "t.textContent.indexOf('未连接')<0 && t.textContent.indexOf('connecting')<0; }",
            timeout=20000)
    except Exception:
        pass
    page.wait_for_timeout(2500 if case["expect_kind"] == "builtin" else 1200)

    forced = None
    if case.get("force"):
        page.evaluate("""(v) => {
          const s = document.getElementById('tryForce');
          s.value = v; s.dispatchEvent(new Event('change'));
        }""", case["force"])
        page.wait_for_timeout(1500)
        forced = page.evaluate("() => document.getElementById('statusText').textContent.trim()")

    probe = None
    if case.get("probe"):
        page.evaluate("""(hex) => {
          document.getElementById('tryHex').value = hex;
          document.getElementById('tryChannel').value = 'output';
          document.getElementById('trySend').click();
        }""", case["probe"])
        page.wait_for_timeout(1200)
        probe = page.evaluate("() => document.getElementById('tryOut').textContent.trim()")

    res = page.evaluate("""() => {
      const txt = (id) => { const e = document.getElementById(id); return e ? e.textContent.trim() : ''; };
      const items = Array.from(document.querySelectorAll('#devList .devitem')).map(x => x.innerText.replace(/\\s+/g,' ').trim());
      const toasts = Array.from(document.querySelectorAll('#log .err')).slice(-3).map(x => x.textContent.trim());
      return {
        status: txt('statusText'), meta: txt('deviceMeta'), probe: txt('probeOut'),
        devitems: items, errors: toasts,
        zoneTitle: txt('zoneTitle'), zoneCount: document.querySelectorAll('#zones .zchip').length,
        frames: window.__mockFrames(),
        warn: (document.getElementById('warnTip') || {}).innerText || '',
        forcedStatus: null, probeOut: null
      };
    }""")
    res["forcedStatus"] = forced
    res["probeOut"] = probe
    return res


def summarize(case, res):
    fam_frames = res["frames"]
    kinds = [ln for ln in res["devitems"]]
    ctrl = res["status"].startswith("就绪") or "已下发" in res["status"]
    return {
        "key": case["key"], "family": case["family"], "name": case["name"],
        "expect_kind": case["expect_kind"], "expect_ctrl": case["expect_ctrl"],
        "status": res["status"], "meta": res["meta"],
        "controllable": ctrl,
        "frame_count": len(fam_frames),
        "channels": sorted({f["ch"] for f in fam_frames}),
        "devitems": kinds,
        "zone_count": res["zoneCount"],
        "errors": res["errors"],
        "warn": (res["warn"] or "")[:160],
        "forced": res.get("forcedStatus"),
        "probe": res.get("probeOut"),
        "frames": fam_frames,
    }


def load_extra(path):
    """--extra：把 tools/afx-intake.py 从用户上报包生成的用例并进来。"""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    cases = data if isinstance(data, list) else data.get("cases", [])
    for c in cases:
        c.setdefault("expect_ctrl", True)
        c.setdefault("expect_kind", "unknown")
    return cases


def main():
    extra = []
    argv = sys.argv[1:]
    if "--extra" in argv:
        extra = load_extra(argv[argv.index("--extra") + 1])
    srv = serve()
    time.sleep(1.0)
    results = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path="/usr/local/bin/chromium",
                                         args=["--no-sandbox"], headless=True)
            ctx = browser.new_context(viewport={"width": 1440, "height": 1000})
            if os.environ.get("AFX_ONLY_EXTRA"):
                suite = extra or []
            else:
                suite = CASES + [MULTI] + EXTRA + extra
            for case in suite:
                page = ctx.new_page()
                page.add_init_script(INIT_JS)
                page.goto(BASE + "/alienfx-deck/", wait_until="domcontentloaded", timeout=45000)
                page.wait_for_function("() => !!window.__afxPanelConnect", timeout=20000)
                page.wait_for_timeout(400)
                try:
                    res = run_case(page, case)
                except Exception as e:
                    res = {"status": "异常: " + str(e)[:120], "meta": "", "devitems": [], "errors": [str(e)[:200]],
                           "zoneCount": 0, "frames": [], "warn": "", "probe": ""}
                row = summarize(case, res)
                results.append(row)
                print(f'{row["key"]:16s} {row["status"][:28]:30s} frames={row["frame_count"]:4d} '
                      f'ctrl={row["controllable"]}', flush=True)
                page.close()
            # ---- 上报包：连一台 APIv4 设备后生成（--extra 单验模式跳过），逐字段核对，并留一份给 tools/afx-intake.py 当样本
            if not os.environ.get("AFX_ONLY_EXTRA"):
                rep_page = ctx.new_page()
                rep_page.add_init_script(INIT_JS)
                rep_page.goto(BASE + "/alienfx-deck/", wait_until="domcontentloaded", timeout=45000)
                rep_page.wait_for_function("() => !!window.__afxPanelReport", timeout=20000)
                rep_page.evaluate("(s) => window.__mockSet(s)", [CASES[2]])
                rep_page.evaluate("() => window.__afxPanelConnect('all')")
                rep_page.wait_for_timeout(1500)
                rep = rep_page.evaluate("() => window.__afxPanelReport()")
                checks = []
                checks.append(("schema", rep.get("schema") == "afx.device-report/1"))
                d0 = (rep.get("devices") or [{}])[0]
                checks.append(("vid/pid", d0.get("vid") == "0x187C" and d0.get("pid") == "0x0550"))
                checks.append(("kind", d0.get("kind") == "legacy34"))
                checks.append(("writable", d0.get("writable") is True))
                col0 = (d0.get("collections") or [{}])[0]
                checks.append(("collection", col0.get("u") == "0xFF00/0x01" and "0:34B" in (col0.get("feat") or [])))
                # 上报入口在控制台页的控制坞里；本 context 的 afxPane 可能停在上个用例的页，先切回来
                rep_page.click("#tabCtrl")
                rep_page.wait_for_timeout(300)
                vis = rep_page.evaluate("() => { var b = document.getElementById('btnReport'); if (!b) return false;"
                                        "var r = b.getBoundingClientRect(); return r.width > 0 && r.height > 0; }")
                checks.append(("entry visible", bool(vis)))
                # 一键：点按钮 → 生成包 + 开窗
                popup_ok, filled, pop_url = False, False, ""
                try:
                    with rep_page.expect_popup(timeout=6000) as pi:
                        rep_page.click("#btnReport")
                    pop = pi.value
                    popup_ok = True
                    # 弹窗先落在 about:blank，包生成完才导航过去：最多等 5s 再读 URL
                    try:
                        pop.wait_for_url("**/rockjesus-blog/**", timeout=5000)
                    except Exception:
                        pass
                    pop_url = pop.url
                    try:
                        pop.close()
                    except Exception:
                        pass
                except Exception:
                    popup_ok = False
                rep_page.wait_for_timeout(800)
                filled = bool(rep_page.evaluate("() => (document.getElementById('rpJson').value || '').length > 80"))
                checks.append(("one-click popup", popup_ok))
                # 未登录 GitHub 时会被重定向成 /login?return_to=<编码后的工单地址>，解码后再判
                checks.append(("repo blog",
                               "github.com/RockJesus/rockjesus-blog/issues/new" in urllib.parse.unquote(pop_url or "")))
                checks.append(("one-click filled", filled))
                print("上报包 " + " ".join(("✓" if ok else "✗") + name for name, ok in checks), flush=True)
                with open(os.path.join(OUT_DIR, "intake-sample.json"), "w", encoding="utf-8") as f:
                    json.dump(rep, f, ensure_ascii=False, indent=1)
                results.append({"key": "report", "family": "上报包", "name": "v4 设备一键上报",
                                "expect_kind": "legacy34", "expect_ctrl": all(ok for _, ok in checks),
                                "status": " ".join(("✓" if ok else "✗") + n for n, ok in checks),
                                "meta": "", "controllable": all(ok for _, ok in checks),
                                "frame_count": 0, "channels": [], "devitems": [], "zone_count": 0,
                                "errors": [], "warn": "", "forced": None, "probe": None, "frames": []})
                rep_page.close()

                # ---- 侧栏卡片：灯控台页连上设备后，卡片必须给出可点的键
                sb = ctx.new_page()
                sb.add_init_script(INIT_JS)
                sb.goto(BASE + "/alienfx-deck/", wait_until="domcontentloaded", timeout=45000)
                sb.wait_for_function("() => !!document.getElementById('rj-afx-quick') && !!window.__afxPanelConnect", timeout=20000)
                s_checks = []
                s_checks.append(("hidden before", sb.evaluate(
                    "() => getComputedStyle(document.getElementById('rjAqPresets')).display === 'none'")))
                aw_case = next(c for c in CASES if c["key"] == "mouse-aw558")
                sb.evaluate("(s) => window.__mockSet(s)", [aw_case])
                sb.evaluate("() => window.__afxPanelConnect('all')")
                sb.wait_for_function("() => document.getElementById('rj-afx-quick').getAttribute('data-state') === 'ready'", timeout=20000)
                sb.wait_for_timeout(500)
                s_checks.append(("grid after", sb.evaluate(
                    "() => getComputedStyle(document.getElementById('rjAqPresets')).display === 'grid'"
                    " && document.querySelectorAll('#rjAqPresets button').length >= 6")))
                s_checks.append(("bri visible", sb.evaluate(
                    "() => { var r = document.getElementById('rjAqBri').getBoundingClientRect(); return r.height > 0 }")))
                before = sb.evaluate("() => window.__mockFrames().length")
                sb.click("#rjAqPresets button")
                sb.wait_for_timeout(1200)
                s_checks.append(("click sends", sb.evaluate("() => window.__mockFrames().length") > before))
                # 卡片 → 面板：点「渐变」= AWCC EffectID 1，面板那枚胶囊必须跟着亮
                s_checks.append(("card→panel effect", sb.evaluate(
                    "() => { var b = document.querySelector('#awEffects button[data-eff=\"1\"]');"
                    " return !!b && b.getAttribute('aria-pressed') === 'true' }")))
                # 面板 → 卡片：面板点「官方蓝」(EffectID 19)，卡片该高亮「原厂」且头部报「原厂」
                # 面板分页后 AW558 卡在灯区页，点它之前先切页
                sb.click("#tabZones")
                sb.wait_for_timeout(400)
                sb.click('#awEffects button[data-eff="19"]')
                sb.wait_for_timeout(500)
                s_checks.append(("panel→card effect", sb.evaluate(
                    "() => { var b = document.querySelector('#rjAqPresets button[data-fx=\"blue\"]');"
                    " var on = b && b.classList.contains('is-on');"
                    " var nm = document.getElementById('rjAqFxName').textContent;"
                    " return on && nm === '原厂' }")))
                # 亮度双向：面板拖到 55 → 卡片 55；卡片拖到 80 → 面板 80
                sb.click("#tabCtrl")
                sb.wait_for_timeout(400)
                sb.evaluate("() => { var e = document.getElementById('brightness');"
                            " e.value = '55'; e.dispatchEvent(new Event('input', {bubbles: true})); }")
                sb.wait_for_timeout(300)
                s_checks.append(("panel→card bright", sb.evaluate(
                    "() => document.getElementById('rjAqBri').value === '55'")))
                sb.evaluate("() => { var e = document.getElementById('rjAqBri');"
                            " e.value = '80'; e.dispatchEvent(new Event('input', {bubbles: true})); }")
                sb.wait_for_timeout(500)
                s_checks.append(("card→panel bright", sb.evaluate(
                    "() => document.getElementById('brightness').value === '80'")))
                print("侧栏卡片 " + " ".join(("✓" if ok else "✗") + n for n, ok in s_checks), flush=True)
                results.append({"key": "sidecard", "family": "侧栏卡片", "name": "连上后给键",
                                "expect_kind": "mouse5a", "expect_ctrl": all(ok for _, ok in s_checks),
                                "status": " ".join(("✓" if ok else "✗") + n for n, ok in s_checks),
                                "meta": "", "controllable": all(ok for _, ok in s_checks),
                                "frame_count": sb.evaluate("() => window.__mockFrames().length"),
                                "channels": [], "devitems": [], "zone_count": 0,
                                "errors": [], "warn": "", "forced": None, "probe": None, "frames": []})
                sb.close()

                # ---- 同步 · 键盘档：卡片「心跳」↔ 面板 heartbeat / cyber
                k4 = next(c for c in CASES if c["key"] == "v3-17r4")
                s4 = ctx.new_page()
                s4.add_init_script(INIT_JS)
                s4.goto(BASE + "/alienfx-deck/", wait_until="domcontentloaded", timeout=45000)
                s4.wait_for_function("() => !!document.getElementById('rj-afx-quick') && !!window.__afxPanelConnect", timeout=20000)
                s4.evaluate("(s) => window.__mockSet(s)", [k4])
                s4.evaluate("() => window.__afxPanelConnect('all')")
                s4.wait_for_function("() => document.getElementById('rj-afx-quick').getAttribute('data-state') === 'ready'", timeout=20000)
                s4.wait_for_timeout(500)
                q_checks = []
                s4.click('#rjAqPresets button[data-fx="heart"]')
                s4.wait_for_timeout(1200)
                q_checks.append(("card→panel mode", s4.evaluate(
                    "() => { var b = document.querySelector('#modes button[data-mode=\"heartbeat\"]');"
                    " return !!b && b.getAttribute('aria-pressed') === 'true' }")))
                s4.click('#modes button[data-mode="cyber"]')
                s4.wait_for_timeout(400)
                q_checks.append(("panel→card mode", s4.evaluate(
                    "() => { var b = document.querySelector('#rjAqPresets button[data-fx=\"cyber\"]');"
                    " var nm = document.getElementById('rjAqFxName').textContent;"
                    " return !!b && b.classList.contains('is-on') && nm === '赛博' }")))
                # 面板还在「赛博」时卡片点「双区」：面板要跟着换成双区那 11 色（mode 记作 static）
                s4.click('#rjAqPresets button[data-fx="duo"]')
                s4.wait_for_timeout(1200)
                q_checks.append(("duo cols mirrored", s4.evaluate(
                    "() => { var st = window.__afxPanelState();"
                    " if (!st.cols || st.cols.length !== 11) return false;"
                    " var a = st.cols[0].toUpperCase(), b = st.cols[10].toUpperCase();"
                    " return a !== b && document.querySelector('#modes button[data-mode=\"static\"]')"
                    "   .getAttribute('aria-pressed') === 'true' }")))
                print("同步 ⇄ 面板  " + " ".join(("✓" if ok else "✗") + n for n, ok in q_checks), flush=True)
                results.append({"key": "sync", "family": "面板同步", "name": "双向实时同步",
                                "expect_kind": "builtin", "expect_ctrl": all(ok for _, ok in q_checks),
                                "status": " ".join(("✓" if ok else "✗") + n for n, ok in q_checks),
                                "meta": "", "controllable": all(ok for _, ok in q_checks),
                                "frame_count": s4.evaluate("() => window.__mockFrames().length"),
                                "channels": [], "devitems": [], "zone_count": 0,
                                "errors": [], "warn": "", "forced": None, "probe": None, "frames": []})
                s4.close()
                browser.close()
    finally:
        srv.terminate()

    with open(os.path.join(OUT_DIR, "raw_results.json"), "w", encoding="utf-8") as f:
        json.dump({"at": datetime.datetime.now().isoformat(timespec="seconds"),
                   "results": results}, f, ensure_ascii=False, indent=1)
    print("写入 raw_results.json")


if __name__ == "__main__":
    main()
