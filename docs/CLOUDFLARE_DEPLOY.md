# Cloudflare Workers 部署

`wrangler.jsonc` 把 `app/` 作为 Workers Static Assets 发布。Worker 没有后端脚本；账号、支付、分析和云同步仍由本地模式停用。

## 部署

```powershell
npm ci
npm run check
npx wrangler deploy --config wrangler.jsonc
```

部署前可运行 `npx wrangler deploy --config wrangler.jsonc --dry-run`，确认 Wrangler 读取完整 `app/` 目录。部署后运行：

```powershell
npm run check:live
npm run check:live -- https://目标地址/
npm run check:live:hash
```

检查器会逐个请求 `app/` 中的文件，并额外检查 `/`、`/api/status` 及所有 `index.html` 的目录路由；下载残留 `.part` 文件不计入发布。
默认模式用 `HEAD` 快速检查状态；`check:live:hash` 会下载并逐个比较线上与本地文件的 SHA-256。

## 地址规则

配置中的 `name` 是 Worker 名称，当前为 `ni-dreambook`。Cloudflare 的 workers.dev 地址按“Worker 名称 + 账号 workers.dev 子域”组成；当前账号子域为 `ncz1993107`，因此部署地址是：

`https://ni-dreambook.ncz1993107.workers.dev/`

`https://ni-dreambook.workers.dev/` 不是当前账号的 Worker 路由。它解析到非当前 Worker 的地址并未完成可用的 TLS/Worker 响应。要使用这个精确主机名，需要在 Cloudflare 控制台配置一个自己拥有的自定义域名，或先变更账号的 workers.dev 子域，再按 Cloudflare 生成的完整 Worker 地址访问；不能通过把 `name` 改成同名来省略账号子域。

## 资源与缓存

静态资源随 Worker 一起发布。语言切换依赖 `books/index.json`、`books/<id>/lang/<code>.json`、对应语音和封面；`npm run check` 校验本地目录闭包，`npm run check:live` 校验线上逐文件返回。

如果旧边缘缓存仍显示旧页面，先用带当前部署的地址重新加载，再检查 `src/main.js`、`src/i18n.js`、`books/index.json` 和目标语言 JSON 的响应。线上资源返回 200 但页签标题未变时，确认已部署包含 `applyLanguage()` 中的 `document.title` 更新。

## 路由与安全

- `html_handling: auto-trailing-slash` 保证 `/stories/<id>/` 目录页落到对应 `index.html`。
- `not_found_handling: none` 保持缺失资源为 404，避免把资源错误伪装成首页成功。
- `app/_headers` 保留本地 CSP；模型纹理需要 `blob:` 和 `data:`，远程源仍被禁止。
- `app/_redirects` 将 `/api/status` 指向本地状态 JSON。

Cloudflare 文档：[workers.dev](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/)、[Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/)。
