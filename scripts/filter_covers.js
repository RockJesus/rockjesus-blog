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
 * 安全阀：死链占比 > 70% 时不写文件（多半是代理改了行为或网络被墙），
 * 宁可留几条 404 也不要把整张歌单的封面全打成默认图。
 *
 * 用法：
 *   node scripts/filter_covers.js [file]         默认 public/data/playlist.json
 *   node scripts/filter_covers.js --refresh      忽略缓存重探
 * 环境变量：
 *   COVER_CONCURRENCY  并发数，默认 10
 *   COVER_TIMEOUT      单条超时 ms，默认 6000
 */
const fs = require('fs');
const path = require('path');
const https = require('https');

const FILE = process.argv.slice(2).find(a => !a.startsWith('--')) || 'public/data/playlist.json';
const REFRESH = process.argv.includes('--refresh');
const CACHE_FILE = path.resolve('.cover-probe.json');
const LOCAL_FALLBACK = '/img/pl-cover-default.webp';

const CONC = Math.max(1, parseInt(process.env.COVER_CONCURRENCY || '10', 10));
const TIMEOUT = Math.max(1000, parseInt(process.env.COVER_TIMEOUT || '6000', 10));
const DEAD_RATIO_MAX = 0.7;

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

function loadCache() {
  try { return JSON.parse(fs.readFileSync(CACHE_FILE, 'utf8')); } catch (e) { return {}; }
}

async function main() {
  const file = path.resolve(FILE);
  if (!fs.existsSync(file)) { console.log('missing', path.relative(process.cwd(), file)); return; }
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  const tracks = Array.isArray(data.tracks) ? data.tracks : [];

  const cache = REFRESH ? {} : loadCache();
  const need = [];
  const seen = new Set();
  for (const t of tracks) {
    const mid = midOf(t && t.cover);
    if (!mid || seen.has(mid)) continue;
    seen.add(mid);
    if (!cache[mid] || cache[mid] === 'unknown') need.push(mid);
  }

  if (need.length) {
    // 只探「还不认识」的，已判定的零请求
    process.stdout.write(`probe ${need.length}/${seen.size} covers... `);
    let n = 0;
    await pool(need, async mid => {
      cache[mid] = await probe(mid);
      if (++n % 25 === 0) process.stdout.write(`${n} `);
    });
    console.log('done');
  }

  const deadMids = new Set(Object.keys(cache).filter(k => cache[k] === 'dead'));
  const judged = Object.keys(cache).filter(k => cache[k] !== 'unknown');
  const ratio = judged.length ? deadMids.size / judged.length : 0;

  if (judged.length >= 20 && ratio > DEAD_RATIO_MAX) {
    console.log('abort: dead ratio ' + (ratio * 100).toFixed(0) + '% > ' + (DEAD_RATIO_MAX * 100) + '%，代理行为可能变了，不写文件');
    return;
  }

  let replaced = 0;
  for (const t of tracks) {
    const mid = midOf(t && t.cover);
    if (mid && cache[mid] === 'dead' && t.cover !== LOCAL_FALLBACK) {
      t.cover = LOCAL_FALLBACK;
      replaced++;
    }
  }

  fs.writeFileSync(CACHE_FILE, JSON.stringify(cache, null, 0) + '\n');
  if (replaced) {
    fs.writeFileSync(file, JSON.stringify({
      updated: data.updated,
      total: data.total,
      playable: data.playable,
      tracks
    }));
  }
  console.log(`covers: ${replaced}/${tracks.length} 换成默认图 · 判定 ${judged.length} 条（死 ${deadMids.size}）· 未知 ${Object.keys(cache).length - judged.length}`);
}

if (require.main === module) main();
module.exports = { probe, midOf, LOCAL_FALLBACK };
