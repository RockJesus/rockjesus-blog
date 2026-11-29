/**
 * RockJesus.cn — /api/stats 统计代理（Cloudflare Worker + Durable Object）
 * ---------------------------------------------------------------------------
 * 背景：2026-11-07 上线的 Deno Deploy 版本（workers/deno/stats-api.ts）在
 * 2026-11-21 之后被平台按「月度额度用尽」暂停（503 USAGE_EXCEEDED），
 * 前端拿不到数据只能回落静态 visitors.json，访客分布与文章阅读量全部冻住。
 *
 * 本文件把统计搬到 Cloudflare Workers，并且**不再依赖 Upstash**：
 *   · 计数存在一个 Durable Object（SQLite 后端）里，单实例原子自增；
 *   · 免费计划即可用（Worker 请求 10 万/天、SQL 写入 10 万行/天，按天重置）；
 *   · 没有任何第三方数据库 token，前端依旧只认 /api/stats 这一套契约。
 *
 * 部署：
 *   cd workers/stats-do && wrangler login && wrangler deploy
 *   wrangler secret put ADMIN_KEY      # 仅用于导入历史种子 / 导出备份
 *   拿到 https://<name>.<subdomain>.workers.dev/api/stats 后，
 *   把 source/js/player.js 的 STATS_API 指过去即可（本文件不改契约）。
 *
 * 接口契约（与 source/js/player.js 对齐，改动需同步两端）：
 *   GET /api/stats                         → { visits: { CN: 994, ... } }
 *   GET /api/stats?incr=CN                 → 访客国家 +1，返回同一结构
 *   GET /api/stats?pv=<path>               → 文章 +1，返回 { pv: { "<path>": 12 } }
 *   GET /api/stats?pv=<path>&only=1        → 只读不计数（同会话重复进入时用）
 *   GET /api/stats?incr=CN&pv=/qa/         → 两者同时，返回 { visits, pv }
 *   POST /api/stats?seed=1                 → 导入种子（需 X-Admin-Key），body = { visits, pv }
 *   GET  /api/stats?dump=1                 → 导出全量（需 X-Admin-Key）
 *
 * 安全：
 *   · 只暴露 visits_<CC> / pv_<path> 两类键，键名在 DO 内拼装，不接受任意键
 *   · path 白名单化（必须 / 开头、无 ..、长度受限）
 *   · CORS 只放行本站，其余来源 403，避免被当免费计数器刷
 *   · 种子/导出走 ADMIN_KEY，密钥只存 secret，不落仓库
 */

const ALLOWED_ORIGINS = [
  'https://rockjesus.cn',
  'https://www.rockjesus.cn',
  'http://localhost:4000',   // hexo s
  'http://localhost:8081',   // 本地静态预览
  'http://localhost:8012',   // 本地静态预览（http.server）
  'http://127.0.0.1:8012',
];

const MAX_PV_KEY_LEN = 200;

/* ---------------- 参数校验 ---------------- */
function normalizePath(raw) {
  if (!raw || typeof raw !== 'string') return null;
  if (raw.length > MAX_PV_KEY_LEN) return null;
  if (!raw.startsWith('/')) return null;
  if (raw.includes('..')) return null;
  if (/[^\w\-./%~\u4e00-\u9fa5]/.test(raw)) return null;
  return raw;
}

function json(body, status = 200, origin) {
  const headers = {
    'Content-Type': 'application/json; charset=utf-8',
    // 计数是实时数据，禁止任何中间层缓存（GitHub Pages 的 Fastly 在前）
    'Cache-Control': 'no-store, no-cache, must-revalidate, max-age=0',
  };
  if (origin) headers['Access-Control-Allow-Origin'] = origin;
  return new Response(JSON.stringify(body), { status, headers });
}

/* ---------------- Worker 入口 ---------------- */
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get('Origin') || '';
    const allowedOrigin = ALLOWED_ORIGINS.includes(origin) ? origin : null;

    // 预检
    if (request.method === 'OPTIONS') {
      if (!allowedOrigin) return new Response(null, { status: 403 });
      return new Response(null, {
        status: 204,
        headers: {
          'Access-Control-Allow-Origin': allowedOrigin,
          'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
          'Access-Control-Allow-Headers': 'Content-Type, X-Admin-Key',
          'Access-Control-Max-Age': '86400',
        },
      });
    }

    if (request.method !== 'GET' && request.method !== 'POST') {
      return json({ error: 'method not allowed' }, 405, allowedOrigin);
    }

    // 跨域来源校验：浏览器会带 Origin，非本站一律拒绝
    // （curl / 服务端请求没有 Origin，放行以便运维排查）
    if (origin && !allowedOrigin) {
      return json({ error: 'forbidden origin' }, 403, allowedOrigin);
    }

    const p = url.searchParams;
    const stub = env.COUNTER.get(env.COUNTER.idFromName('global'));
    const call = async payload => {
      const r = await stub.fetch('https://do/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!r.ok) throw new Error('do ' + r.status);
      return r.json();
    };

    // —— 运维口：种子导入 / 全量导出（需 ADMIN_KEY）——
    if (p.has('seed') || p.has('dump')) {
      const key = request.headers.get('X-Admin-Key') || '';
      if (!env.ADMIN_KEY || key !== env.ADMIN_KEY) {
        return json({ error: 'unauthorized' }, 401, allowedOrigin);
      }
      if (p.has('dump')) {
        return json(await call({ op: 'dump' }), 200, allowedOrigin);
      }
      let body;
      try { body = await request.json(); } catch (e) { return json({ error: 'bad json' }, 400, allowedOrigin); }
      const res = await call({
        op: 'seed',
        visits: (body && body.visits) || {},
        pv: (body && body.pv) || {},
      });
      return json(res, 200, allowedOrigin);
    }

    // 兼容前端两种写法：pv=/qa/（+1 计数）与 pv=/qa/&only=1（只读）
    const rawPv = p.get('pv');
    const pvOnly = p.get('only') === '1' || p.get('readonly') === '1';
    const incr = p.get('incr');   // 国家代码

    let cleanPv = null;
    if (rawPv !== null) {
      cleanPv = normalizePath(rawPv);
      if (!cleanPv) return json({ error: 'invalid pv path' }, 400, allowedOrigin);
    }

    if (incr !== null && !/^[A-Za-z]{2}$/.test(incr)) {
      return json({ error: 'invalid country code' }, 400, allowedOrigin);
    }

    try {
      const body = {};

      // —— 文章阅读量 ——
      if (cleanPv) {
        const r = await call({ op: pvOnly ? 'get' : 'incr', key: 'pv_' + cleanPv });
        // 返回结构必须与前端一致：{ pv: { "<path>": 数值 } }
        body.pv = { [rawPv]: (r && r.v) || 0 };
      }

      // —— 访客国家分布 ——
      if (incr !== null) {
        if (incr.toUpperCase() !== 'XX') await call({ op: 'incr', key: 'visits_' + incr.toUpperCase() });
        body.visits = (await call({ op: 'visits' })).visits || {};
      } else if (!cleanPv) {
        // 无参数 = 只读访客分布（首页地球图用）
        body.visits = (await call({ op: 'visits' })).visits || {};
      }

      return json(body, 200, allowedOrigin);
    } catch (e) {
      // 不把内部错误细节透给前端，只回 502 让前端走降级
      console.error('stats error:', e.message);
      return json({ error: 'upstream' }, 502, allowedOrigin);
    }
  },
};

/* ---------------- Durable Object：单实例 SQLite 计数 ---------------- */
export class StatsCounter {
  constructor(ctx) {
    this.ctx = ctx;
    ctx.storage.sql.exec(
      'CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v INTEGER NOT NULL DEFAULT 0)'
    );
  }

  async fetch(request) {
    const msg = await request.json();
    const sql = this.ctx.storage.sql;
    const op = msg.op;

    if (op === 'incr') {
      // 冲突时自增；RETURNING 直接拿到新值，单实例内天然串行
      const rows = sql.exec(
        'INSERT INTO kv (k, v) VALUES (?, 1) ON CONFLICT(k) DO UPDATE SET v = v + 1 RETURNING v',
        msg.key
      ).toArray();
      return Response.json({ v: rows[0].v });
    }

    if (op === 'get') {
      const rows = sql.exec('SELECT v FROM kv WHERE k = ?', msg.key).toArray();
      return Response.json({ v: rows.length ? rows[0].v : 0 });
    }

    if (op === 'visits') {
      const rows = sql.exec("SELECT k, v FROM kv WHERE k LIKE 'visits_%'").toArray();
      const out = {};
      for (const r of rows) out[r.k.slice(7)] = r.v;
      return Response.json({ visits: out });
    }

    if (op === 'seed') {
      let n = 0;
      for (const [cc, val] of Object.entries(msg.visits || {})) {
        if (!/^[A-Za-z]{2}$/.test(cc)) continue;
        const v = parseInt(val, 10);
        if (!(v > 0)) continue;
        // MAX 而不是覆盖：种子只在比现有值大时生效，重复导入无副作用
        sql.exec(
          'INSERT INTO kv (k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v = MAX(v, excluded.v)',
          'visits_' + cc.toUpperCase(), v
        );
        n++;
      }
      for (const [path, val] of Object.entries(msg.pv || {})) {
        const clean = normalizePath(path);
        if (!clean) continue;
        const v = parseInt(val, 10);
        if (!(v > 0)) continue;
        sql.exec(
          'INSERT INTO kv (k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v = MAX(v, excluded.v)',
          'pv_' + clean, v
        );
        n++;
      }
      return Response.json({ seeded: n });
    }

    if (op === 'dump') {
      const rows = sql.exec('SELECT k, v FROM kv').toArray();
      const visits = {}, pv = {};
      for (const r of rows) {
        if (r.k.startsWith('visits_')) visits[r.k.slice(7)] = r.v;
        else if (r.k.startsWith('pv_')) pv[r.k.slice(3)] = r.v;
      }
      return Response.json({ visits, pv });
    }

    return Response.json({ error: 'unknown op' }, { status: 400 });
  }
}
