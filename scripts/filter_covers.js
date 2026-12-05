/* 封面清理：把「代理必然给不出图」的封面换成站内默认图，避免每次开页面白跑 404。
 *
 * 背景：歌单里 729 首的 cover 全部指向第三方代理
 *   https://api.vlssu.com/meting/?server=tencent&type=cover&id=<mid>
 * 代理在 QQ 侧没有专辑图时会 302 到
 *   https://y.gtimg.cn/music/photo_new/T002R90x90M000.jpg
 * 这张「无封面」占位图在腾讯侧已经 404。于是每个页面都会发一次必然失败的请求，
 * 再靠 player.js 的 img.onerror 兜到 /img/pl-cover-default.webp。视觉没问题，
 * 但每次首屏白跑一趟（控制台里稳定一条 404，巡检时最难判断是不是真 bug）。
 *
 * 做法：构建期对每个**没缓存过的** mid 发一次 HEAD，只看重定向目标：
 *   3xx + Location 含 T002R90x90M000  → 占位图，死链，改站内默认图
 *   3xx + 其它 gtimg 地址              → 真封面，保留
 *   非 3xx（200/4xx/5xx）              → 代理没给图，按死链处理
 *   网络异常 / 超时                    → 不确定，保持原样（运行时 onerror 仍兜底）
 * 结论按 mid 缓存在仓库根的 .cover-probe.json 里（随仓库提交），
 * 稳态构建零网络请求；歌单新增曲目时只多探那几条。
 *
 * 缓存会过期：QQ 侧后来补上专辑图的曲目，如果一直沿用旧的「死」判定，
 * 就会永久显示站内默认图。所以每条结论带时间戳，超过 TTL（默认 30 天）
 * 的按「最老优先」重探，单次构建最多重探 MAX_PROBE 条（默认 150），
 * 729 首大约 5 次构建轮完一遍，不会让某次 CI 突然多跑七百个请求。
 *
 * 人工钉选：cover-overrides.json（仓库根，不能放 scripts/ ——Hexo 会把 scripts/ 下
 * 每个文件当插件 eval，放个 .json 进去每次构建都报 SyntaxError）。
 *
 * 安全阀：死链占比 > 70% 时不写文件（多半是代理改了行为或网络被墙），
 * 宁可留几条 404 也不要把整张歌单的封面全打成默认图。
 *
 * 用法：
 *   node scripts/filter_covers.js [file]         默认 public/data/playlist.json
 *   node scripts/filter_covers.js --refresh      忽略缓存重探
 * 环境变量：
 *   COVER_CONCURRENCY  并发数，默认 10
 *   COVER_TIMEOUT      单条超时 ms，默认 6000
 *   COVER_TTL_DAYS     缓存有效期（天），默认 30
 *   COVER_MAX_PROBE    单次最多重探条数，默认 150
 */
const fs = require('fs');
const path = require('path');
const https = require('https');

const FILE = process.argv.slice(2).find(a => !a.startsWith('--')) || 'public/data/playlist.json';
const REFRESH = process.argv.includes('--refresh');
const CACHE_FILE = path.resolve('.cover-probe.json');
const OVERRIDE_FILE = path.resolve('cover-overrides.json');
const LOCAL_FALLBACK = '/img/pl-cover-default.webp';

const CONC = Math.max(1, parseInt(process.env.COVER_CONCURRENCY || '10', 10));
const TIMEOUT = Math.max(1000, parseInt(process.env.COVER_TIMEOUT || '6000', 10));
const DEAD_RATIO_MAX = 0.7;
const TTL_MS = Math.max(1, parseInt(process.env.COVER_TTL_DAYS || '30', 10)) * 86400000;
const MAX_PROBE = Math.max(1, parseInt(process.env.COVER_MAX_PROBE || '150', 10));

/* 占位图文件名恰好是 T002R90x90M000.jpg；真封面是 T002R90x90M000<专辑mid>.jpg，
   带同前缀，所以只能整名比对，不能用 includes。 */
function isDeadLocation(loc) {
  const name = String(loc || '').split('?')[0].split('/').pop();
  return name === 'T002R90x90M000.jpg';
}

function midOf(url) {
  const m = /[?&]id=([^&]+)/.exec(url || '');
  return m ? decodeURIComponent(m[1]) : null;
}

// 只看响应头，不下载图片。重定向一律不跟随。
function probe(mid) {
  const url = `https://api.vlssu.com/meting/?server=tencent&type=cover&id=${encodeURIComponent(mid)}`;
  return new Promise(resolve => {
    let req = null;
    let settled = false;
    const done = v => { if (settled) return; settled = true; try { req && req.destroy(); } catch (e) {} resolve(v); };
    const timer = setTimeout(() => done('unknown'), TIMEOUT);
    try {
      req = https.request(url, { method: 'HEAD', headers: { 'User-Agent': 'rockjesus-blog/cover-probe' } }, res => {
        clearTimeout(timer);
        const code = res.statusCode || 0;
        const loc = res.headers.location || '';
        res.resume();
        if (code >= 300 && code < 400) return done(isDeadLocation(loc) ? 'dead' : (loc ? 'ok' : 'dead'));
        if (code === 200) {
          const ct = String(res.headers['content-type'] || '');
          return done(ct.startsWith('image/') ? 'ok' : 'dead');
        }
        return done(code >= 400 ? 'dead' : 'unknown');
      });
      req.on('error', () => { clearTimeout(timer); done('unknown'); });
      req.end();
    } catch (e) {
      clearTimeout(timer);
      done('unknown');
    }
  });
}

async function pool(items, worker) {
  let i = 0;
  const run = async () => {
    while (i < items.length) {
      const idx = i++;
      await worker(items[idx], idx);
    }
  };
  await Promise.all(Array.from({ length: Math.min(CONC, items.length) }, run));
}

/* 人工钉选：命中就完全绕开探针，也不再被「死链」规则改回默认图。
   单曲想换一张真封面、或者想强行用默认图看效果，都往这里写一条。 */
function loadOverrides() {
  try {
    const raw = JSON.parse(fs.readFileSync(OVERRIDE_FILE, 'utf8'));
    const o = raw && typeof raw === 'object' ? (raw.overrides || {}) : {};
    const out = {};
    for (const k of Object.keys(o)) {
      const v = o[k];
      if (typeof v === 'string' && v.trim()) out[k] = v.trim();
    }
    return out;
  } catch (e) { return {}; }
}

function loadCache() {
  let raw;
  try { raw = JSON.parse(fs.readFileSync(CACHE_FILE, 'utf8')); } catch (e) { return {}; }
  const out = {};
  for (const k of Object.keys(raw)) {
    const v = raw[k];
    // 旧格式是纯字符串（无时间戳），当作「很久以前判的」，会被逐步重探
    out[k] = typeof v === 'string' ? { v, t: 0 } : { v: v.v || 'unknown', t: v.t || 0 };
  }
  return out;
}

const verdictOf = e => (e && e.v) || 'unknown';

async function main() {
  const file = path.resolve(FILE);
  if (!fs.existsSync(file)) { console.log('missing', path.relative(process.cwd(), file)); return; }
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  const tracks = Array.isArray(data.tracks) ? data.tracks : [];

  const now = Date.now();
  const cache = REFRESH ? {} : loadCache();
  const overrides = loadOverrides();
  const fresh = [];
  const stale = [];
  const seen = new Set();
  for (const t of tracks) {
    // 钉选优先：以曲目自带的 mid 定位（封面被换过也还认得出来）
    const mid = (t && t.mid) || midOf(t && t.cover);
    if (!mid || seen.has(mid)) continue;
    seen.add(mid);
    if (overrides[mid]) continue;   // 人工钉过的不探
    const e = cache[mid];
    if (!e || verdictOf(e) === 'unknown') fresh.push(mid);
    else if (now - e.t > TTL_MS) stale.push(mid);
  }
  // 新曲目优先（它们还没有任何结论），再按最老时间戳补探
  stale.sort((a, b) => (cache[a].t || 0) - (cache[b].t || 0));
  const queue = fresh.concat(stale);
  const need = queue.slice(0, MAX_PROBE);
  const skipped = queue.length - need.length;

  if (need.length) {
    process.stdout.write('probe ' + need.length + '/' + seen.size + ' covers (' + fresh.length + ' new, ' + (need.length - Math.min(fresh.length, need.length)) + ' stale)... ');
    let n = 0;
    await pool(need, async mid => {
      const prev = cache[mid];
      const v = await probe(mid);
      // 网络抖动不该把已确认的结论冲成 unknown（那会把封面重新打回死链）
      if (v === 'unknown' && prev && verdictOf(prev) !== 'unknown') {
        cache[mid] = prev;
      } else {
        cache[mid] = { v, t: now };
      }
      if (++n % 25 === 0) process.stdout.write(n + ' ');
    });
    console.log('done');
  }
  if (skipped > 0) console.log('defer ' + skipped + ' 条过期结论到下次构建（COVER_MAX_PROBE=' + MAX_PROBE + '）');

  const deadMids = new Set(Object.keys(cache).filter(k => verdictOf(cache[k]) === 'dead'));
  const judged = Object.keys(cache).filter(k => verdictOf(cache[k]) !== 'unknown');
  const ratio = judged.length ? deadMids.size / judged.length : 0;

  if (judged.length >= 20 && ratio > DEAD_RATIO_MAX) {
    console.log('abort: dead ratio ' + (ratio * 100).toFixed(0) + '% > ' + (DEAD_RATIO_MAX * 100) + '%，代理行为可能变了，不写文件');
    return;
  }

  let pinned = 0;
  for (const t of tracks) {
    const mid = (t && t.mid) || midOf(t && t.cover);
    if (mid && overrides[mid] && t.cover !== overrides[mid]) {
      t.cover = overrides[mid];
      pinned++;
    }
  }

  let replaced = 0;
  for (const t of tracks) {
    const mid = (t && t.mid) || midOf(t && t.cover);
    if (mid && overrides[mid]) continue;
    if (mid && verdictOf(cache[mid]) === 'dead' && t.cover !== LOCAL_FALLBACK) {
      t.cover = LOCAL_FALLBACK;
      replaced++;
    }
  }

  fs.writeFileSync(CACHE_FILE, JSON.stringify(cache, null, 0) + '\n');
  if (replaced || pinned) {
    fs.writeFileSync(file, JSON.stringify({
      updated: data.updated,
      total: data.total,
      playable: data.playable,
      tracks
    }));
  }
  console.log(`covers: ${replaced}/${tracks.length} 换成默认图 · 钉选 ${pinned} 条 · 判定 ${judged.length} 条（死 ${deadMids.size}）· 未知 ${Object.keys(cache).length - judged.length}`);
}

if (require.main === module) main();
module.exports = { probe, midOf, LOCAL_FALLBACK };
