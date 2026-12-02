#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""歌单守护：线上直链快过期 / 已失效 / 可播数异常时，自动补一次刷新。

放在 GitHub schedule 之外单独跑（每 2 小时），原因是 schedule 本身不可靠：
2026-12-01 15:00 UTC 那轮就整轮没触发，22 小时的 vkey 寿命撑不住这种漏跑。
这条守护不看 cron 准不准，只看线上数据本身健不健康 —— 不健康就再推一次刷新。

判定（命中任一即刷新）：
  * 拉不到线上歌单（CDN/Pages 异常）
  * expires 缺失或距离过期不足 3 小时
  * playable < 300（整批死链或只剩零头）

持续失效（已过期且 6 小时内没有一次成功的同步）时自动开 issue，只开一条不刷屏。
"""
import calendar
import json
import os
import subprocess
import sys
import time
import urllib.request

LIVE = 'https://rockjesus.cn/data/playlist.json'
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0 Safari/537.36')
REFRESH_LEAD = 3 * 3600      # 距过期 3 小时内就提前刷
MIN_PLAYABLE = 300
ISSUE_TITLE = '歌单直链持续失效（自动告警）'


def sh(cmd, **kw):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, **kw)


def gh_json(cmd):
    r = sh('gh ' + cmd)
    if r.returncode != 0:
        print('gh fail: %s\n%s' % (cmd, (r.stderr or '').strip()[:200]), flush=True)
        return None
    try:
        return json.loads(r.stdout or 'null')
    except Exception:
        return None


def iso_to_ts(s):
    if not s:
        return None
    try:
        return calendar.timegm(time.strptime(s, '%Y-%m-%dT%H:%M:%SZ'))
    except Exception:
        return None


def fetch_live():
    for i in range(3):
        try:
            req = urllib.request.Request(LIVE + '?z=%d' % int(time.time() * 1000 + i),
                                         headers={'User-Agent': UA, 'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode('utf-8', 'replace'))
        except Exception as exc:
            print('live fetch try%d: %s' % (i + 1, exc), flush=True)
            time.sleep(5)
    return None


def running(workflow):
    """有正在跑/排队中的运行就不再下发，避免两个任务同时写歌单互相覆盖。"""
    runs = gh_json('run list --workflow=%s.yml --limit 10 --json status' % workflow) or []
    busy = ('in_progress', 'queued', 'pending', 'requested', 'waiting')
    return any((r.get('status') or '') in busy for r in runs)


def last_success_age(workflow):
    data = gh_json('api repos/$GITHUB_REPOSITORY/actions/workflows/%s.yml/runs?status=success&per_page=1' % workflow)
    if not data or not data.get('workflow_runs'):
        return None
    ts = iso_to_ts(data['workflow_runs'][0]['created_at'].replace('+00:00', 'Z')[:19] + 'Z')
    return None if ts is None else int(time.time()) - ts


def open_issue(title):
    issues = gh_json('issue list --state open --search "in:title %s" --json number' % title)
    return bool(issues)


def main():
    now = int(time.time())
    data = fetch_live()
    reasons = []

    if not data:
        reasons.append('线上歌单拉取失败')
        expires_ts, playable = None, 0
    else:
        expires_ts = iso_to_ts(data.get('expires'))
        playable = int(data.get('playable') or 0)
        print('LIVE updated=%s expires=%s playable=%d' % (data.get('updated'), data.get('expires'), playable), flush=True)
        if not expires_ts:
            # 老批次没有 expires 字段：用 updated 兜底推 20 小时
            upd = iso_to_ts(data.get('updated'))
            expires_ts = (upd + 20 * 3600) if upd else None
        if expires_ts and now > expires_ts - REFRESH_LEAD:
            reasons.append('直链过期或即将过期（expires %s）' % data.get('expires'))
        if expires_ts is None:
            reasons.append('无法判断过期时间（无 expires/updated）')
        if playable < MIN_PLAYABLE:
            reasons.append('可播数过低（%d < %d）' % (playable, MIN_PLAYABLE))

    if not reasons:
        print('HEALTHY: 无需刷新', flush=True)
        return

    print('NEED REFRESH: ' + '；'.join(reasons), flush=True)

    # 已经在跑就不再叠加（避免两个工作流同时写歌单互相覆盖）
    dispatched = []
    for wf in ('qq-music-sync',):
        if running(wf):
            print('%s 已在运行，跳过下发' % wf, flush=True)
            continue
        if os.environ.get('GUARD_DRY') == '1':
            print('[dry] 将下发 gh workflow run %s.yml --ref main' % wf, flush=True)
            r = subprocess.CompletedProcess([], 0)
        else:
            r = sh('gh workflow run %s.yml --ref main' % wf)
        print('dispatch %s -> %s' % (wf, 'ok' if r.returncode == 0 else (r.stderr or '').strip()[:160]), flush=True)
        if r.returncode == 0:
            dispatched.append(wf)

    # 判「持续失效」：已过期 + 6 小时内没有一次成功同步 → 开 issue（只开一条）
    expired_now = expires_ts is not None and now > expires_ts + 2 * 3600
    age = last_success_age('qq-music-sync')
    if (expired_now or not data) and (age is None or age > 6 * 3600):
        print('PERSISTENT: 已过期且最近成功同步 %s，准备告警' % ('无记录' if age is None else '%.1f 小时前' % (age / 3600)), flush=True)
        if open_issue(ISSUE_TITLE):
            print('已有未关闭的告警 issue，跳过', flush=True)
        else:
            body = ('自动守护巡检发现歌单直链持续失效。\n\n'
                    '- 原因：%s\n'
                    '- 线上 expires：%s\n'
                    '- 线上 playable：%s\n'
                    '- 本轮下发：%s\n\n'
                    '排查入口：Actions 的 QQ Music Sync 日志；'
                    '线上数据 https://rockjesus.cn/data/playlist.json\n\n'
                    '前端此时会只播种子曲并提示过期，用户端不会出现「列表满但全静音」。') % (
                        '；'.join(reasons), (data or {}).get('expires'), playable,
                        ', '.join(dispatched) or '（均已在下发中，未重复触发）')
            with open('/tmp/music-guard-issue.md', 'w', encoding='utf-8') as f:
                f.write(body)
            print('ISSUE BODY:\n' + body, flush=True)
            if os.environ.get('GUARD_DRY') == '1':
                print('[dry] 将开 issue：%s' % ISSUE_TITLE, flush=True)
                r = subprocess.CompletedProcess([], 0)
            else:
                r = sh('gh issue create --title "%s" --body-file /tmp/music-guard-issue.md' % ISSUE_TITLE)
            print('issue create -> %s' % ('ok' if r.returncode == 0 else (r.stderr or '').strip()[:160]), flush=True)


if __name__ == '__main__':
    main()
