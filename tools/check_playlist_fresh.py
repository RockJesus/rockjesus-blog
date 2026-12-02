#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""部署期顺带体检歌单：过期/可播数过低就自己下发一次刷新。

为什么放在 deploy 里：
  GitHub schedule 不可靠（2026-12-01 整轮漏跑导致全站 22 小时后的直链全 403）。
  但「部署」这件事本身几乎天天发生（发文章、改配置、任何 push），
  拿它当触发点，就不必赌 cron 准点 —— 只要有部署，就有人检查一次歌单。

判定与 Music Guard 一致：expires 缺失 / 距过期不足 3 小时 / playable < 300。
命中就异步下发 QQ Music Sync，不阻塞本次部署（continue-on-error，失败也不挡发布）。
"""
import calendar
import json
import os
import subprocess
import sys
import time

FILE = sys.argv[1] if len(sys.argv) > 1 else 'public/data/playlist.json'
REFRESH_LEAD = 3 * 3600
MIN_PLAYABLE = 300
BUSY = ('in_progress', 'queued', 'pending', 'requested', 'waiting')


def iso_to_ts(s):
    if not s:
        return None
    try:
        return calendar.timegm(time.strptime(s, '%Y-%m-%dT%H:%M:%SZ'))
    except Exception:
        return None


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)


def main():
    try:
        with open(FILE, encoding='utf-8') as f:
            d = json.load(f)
    except Exception as exc:
        print('SKIP: 读不到歌单产物（%s），交给线上守护处理' % exc, flush=True)
        return

    playable = int(d.get('playable') or len(d.get('tracks') or []))
    exp = iso_to_ts(d.get('expires')) or (
        (iso_to_ts(d.get('updated')) + 20 * 3600) if iso_to_ts(d.get('updated')) else None)

    reasons = []
    if exp is None:
        reasons.append('没有 expires/updated，无法判断新鲜度')
    elif time.time() > exp - REFRESH_LEAD:
        reasons.append('直链已过期或 %d 小时内将过期（expires %s）' % (REFRESH_LEAD // 3600, d.get('expires')))
    if playable < MIN_PLAYABLE:
        reasons.append('可播数过低（%d < %d）' % (playable, MIN_PLAYABLE))

    print('PLAYLIST check: updated=%s expires=%s playable=%d' % (d.get('updated'), d.get('expires'), playable), flush=True)
    if not reasons:
        print('HEALTHY: 歌单新鲜，无需补刷', flush=True)
        return

    print('NEED REFRESH: ' + '；'.join(reasons), flush=True)

    r = sh('gh run list --workflow=qq-music-sync.yml --limit 10 --json status')
    try:
        runs = json.loads(r.stdout or '[]')
    except Exception:
        runs = []
    if any((x.get('status') or '') in BUSY for x in runs):
        print('已有 QQ Music Sync 在跑，跳过下发', flush=True)
        return

    if os.environ.get('FRESH_DRY') == '1':
        print('[dry] 将下发 gh workflow run qq-music-sync.yml --ref main', flush=True)
        return
    r = sh('gh workflow run qq-music-sync.yml --ref main')
    print('dispatch qq-music-sync -> %s' % ('ok' if r.returncode == 0 else (r.stderr or '').strip()[:160]), flush=True)


if __name__ == '__main__':
    main()
