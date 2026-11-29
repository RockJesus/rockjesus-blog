# rockjesus.cn 统计代理 — Cloudflare Worker + Durable Object

版本：1.0.0 · 2026-11-29

> **为什么有这个版本**
> 2026-11-07 上线的 Deno Deploy 版（`workers/deno/stats-api.ts`）在 11-21 之后被平台
> 按额度暂停（`503 USAGE_EXCEEDED`），前端 `/api/stats` 全部失败后回落静态
> `data/visitors.json`，于是侧栏「访客分布」和文章「阅读量」都冻住了。
> 本版本把统计搬回 Cloudflare，并**彻底去掉 Upstash 依赖**：计数存在一个
> Durable Object（SQLite 后端）里，键值由 DO 内部拼装，前端契约一个字没变。

## 结构

| 文件 | 作用 |
|---|---|
| `src/index.js` | Worker 入口（CORS 白名单、参数校验、admin 种子/导出）+ `StatsCounter` DO |
| `wrangler.toml` | 绑定 `COUNTER` DO、`new_sqlite_classes` 迁移 |

计数的存储就是 DO 里一张表：`kv(k TEXT PRIMARY KEY, v INTEGER)`。
`visits_<CC>` 存国家计数，`pv_<path>` 存文章阅读量；自增用
`INSERT ... ON CONFLICT DO UPDATE SET v = v + 1 RETURNING v`，单实例串行，天然原子。

## 部署

```bash
cd workers/stats-do
npm i -g wrangler        # 首次
wrangler login           # 浏览器授权一次
wrangler deploy          # 输出 https://rj-stats.<subdomain>.workers.dev
wrangler secret put ADMIN_KEY   # 仅种子导入/备份需要，随机长串
```

免费计划额度：Worker 请求 10 万/天、SQL 写入 10 万行/天，**按天重置**，
不会像按月的额度那样到月中就被整站暂停。

## 境内可达：Netlify 中转站

`*.workers.dev` 在境内被 DNS 污染（同一域名在系统 DNS / DoH / 递归解析里给出
三个不同假 IP，TCP 一律超时），所以线上不能直接用它。曾试过的替代方案与结论：

- `stats.rockjesus.cn` 作为**独立子域 zone** 挂 Cloudflare：官方 Subdomain setup
  仅 **Enterprise** 可用，免费账号面板与 API 都拒收子域（错误 1116）；
- 整域迁 NS 到 Cloudflare：会把 `ha.` / `fn.` / `dyc.` 的 DDNS 记录一起搬走，不可行。

最终用 Netlify 站点做反代中转（国内实测 200/0.6s），站点只有一个 `_redirects`：

```
/api/*  https://rj-stats.<subdomain>.workers.dev/api/:splat  200
```

要点：

- `200` 是**反向代理**（非跳转），POST、`X-Admin-Key`、以及 Worker 返回的
  `Access-Control-Allow-Origin` 都会原样透传，浏览器直接认为在跟自己的域名对话；
- 新站点默认带 **SSO 登录保护**，不关掉外部访客会拿到 401：
  `PATCH https://api.netlify.com/api/v1/sites/<site_id>`，body `{"sso_login":false}`；
- 前端 `STATS_API` 填中转站地址 `https://rockjesus-stats.netlify.app/api/stats`；
- 换中转站/换 Worker 域名时只改 `_redirects` 一行，Worker 与前端都不用动。

## 导入历史种子（可选，但推荐）

新库是空的。用仓库自带的 `Dump Stats Snapshot` workflow（`workflow_dispatch`）
把 Upstash 里旧的 `visits_*` / `pv_*` 导出来，然后：

```bash
curl -X POST "https://rj-stats.<subdomain>.workers.dev/api/stats?seed=1" \
  -H "X-Admin-Key: <ADMIN_KEY>" -H "Content-Type: application/json" \
  --data @stats-snapshot.json
```

`seed` 用 `MAX(旧值, 新值)` 合并，重复导入不会把已经涨上去的计数压回去。

## 接口契约（与 `source/js/player.js` 对齐）

| 请求 | 返回 |
|---|---|
| `GET /api/stats` | `{ visits: { CN: 994, ... } }` |
| `GET /api/stats?incr=CN` | 国家 +1，返回同一结构 |
| `GET /api/stats?pv=/qa/` | 文章 +1，返回 `{ pv: { "/qa/": 12 } }` |
| `GET /api/stats?pv=/qa/&only=1` | 只读不计数 |
| `GET /api/stats?incr=CN&pv=/qa/` | 两者同时返回 |
| `POST /api/stats?seed=1`（`X-Admin-Key`） | 导入种子 |
| `GET /api/stats?dump=1`（`X-Admin-Key`） | 导出全量 |

CORS 白名单：`https://rockjesus.cn`、`https://www.rockjesus.cn`、
`http://localhost:4000`、`http://localhost:8081`、`http://localhost:8012`。

## 与旧版对比

| 项 | Deno Deploy（旧，已停） | 本版本（CF Worker + DO） |
|---|---|---|
| 存储 | Upstash（外部 token） | DO 内嵌 SQLite，无外部依赖 |
| 免费额度 | 按月，超了整站暂停 | 按天，10 万请求/天 |
| 泄露风险 | token 存在云端 env | 无第三方可写 token |
| 前端改动 | — | 仅 `STATS_API` 一行 |
