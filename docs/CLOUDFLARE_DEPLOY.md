# Cloudflare Pages 部署

把 `app/` 这一层部署到 Pages 子域 `dreambook.pages.dev`，与本地 `scripts/serve.py` 行为一致。

## 一次性配置（在 Cloudflare Dashboard 完成）

1. 打开 https://dash.cloudflare.com/ → **Workers & Pages** → **Create application** → **Pages** → **Connect to Git**
2. 选择仓库 `ttttstc/dreambook`，授权 GitHub 访问（Pages + GitHub 集成必须在 Dashboard 完成 OAuth，wrangler 代做不了）
3. **Project name**：填 `dreambook`（决定 `dreambook.pages.dev` 子域）
4. **Production branch**：`feat/storycomet-local-copy`
5. **Build settings**（关键）：
   - Framework preset：**None**
   - Build command：（留空，无构建）
   - Build output directory：（留空）
   - Root directory（**Advanced** 下拉展开）：填 `app` —— 把 290 MB 的 `upstream/` 原始下载目录隔离在外，只部署可编辑副本
6. **Environment variables**：无（OpenAI key 等运行时配置不在本次范围内）
7. 点 **Save and Deploy**，第一次部署通常 1-3 分钟

## 部署后验收清单

访问 `https://dreambook.pages.dev`，跑下面 7 条：

| # | 项 | 期望 |
| --- | --- | --- |
| 1 | 首页加载 | HTML/CSS/importmap 全 200，无 console error |
| 2 | CSP 生效 | DevTools → Network → 任一响应头有 `Content-Security-Policy` |
| 3 | `/api/status` | 直接访问 `https://dreambook.pages.dev/api/status`，返回 33 字节 JSON `{...}` |
| 4 | 3D 场景 | 进任一本书阅读页，Three.js 加载 `.glb` 模型无 CSP 报错 |
| 5 | 本地旁白 | 进 `otto-shy-moon` / `nia-runaway-kite` / `fin-glowing-sea`，点播放预录 mp3 应正常 |
| 6 | OpenAI 兜底 | 设置里选 `openai` 语音 → 检测到 `openai:false` 后回落到 bundled，不白屏 |
| 7 | 故事页 | 直接访问 `/stories/otto-shy-moon/`（带 trailing slash）应返回该故事的 `index.html` |

## 文件映射说明

| 本地文件 | Pages 上的角色 |
| --- | --- |
| `app/api/status.json` | 提供 `/api/status`，前端 `narration.js:213` 在启动时 fetch 它判断 OpenAI 可用性 |
| `app/_redirects` | 把 `/api/status` 重写到 `/api/status.json`（Pages 不像 `serve.py` 那样动态拦截该路径，必须显式 rewrite） |
| `app/_headers` | 把 `scripts/serve.py:39` 的 CSP 头迁过来，Pages 读取后注入到每个响应 |
| `app/stories/<book>/index.html` | 14 个故事详情页，`sitemap.xml` 引用的 `/stories/<book>/` 直接由 Pages 自动 serve |
| `app/books/*/audio/page-N.mp3` | 预录旁白，bundled provider 直接 fetch |
| `app/vendor/...` | 本地 Three.js（importmap 解析为 `/vendor/...`） |
| `app/public/models/toys/*.glb` | 3D 模型，最大 3.4 MB，远低于 Pages 单文件 25 MB 上限 |

`/api/tts` 在本地模式**不会**被调用：`/api/status` 返回 `openai:false`，`provider()` 走 bundled/browser 兜底（见 `app/src/narration.js:226-232`）。故本次不写 Pages Functions，避免引入假后端错觉。

## 后续修改流程

任何对 `app/` 的改动：

```bash
git add app/
git commit -m "..."
git push origin feat/storycomet-local-copy
```

Pages 监听到 push 自动重新部署，无需手动操作。

## 本地预览（无需 Pages）

```bash
python -m http.server 5173 --directory app
# 浏览器打开 http://127.0.0.1:5173/
```

注意：Python 静态服务器不会应用 `_headers` 的 CSP，需要部署后用 Pages 域名验证 CSP。

## 域名与 HTTPS

Pages 自动提供 `https://dreambook.pages.dev` 与 Let's Encrypt 证书。如要绑自有域名，在 Pages 项目 → **Custom domains** 添加并按提示配置 DNS。

## 故障排查

| 现象 | 排查 |
| --- | --- |
| 部署后首页空白 | 检查 `_headers` 的 CSP 是否意外切断 inline script |
| Three.js 加载失败 | 浏览器 console 应提示 CSP `worker-src` / `script-src` 违规 |
| `/api/status` 404 | 确认 Root directory 设为 `app`，文件路径为 `app/api/status.json` |
| 故事详情 404 | 直接访问 URL 必须带 trailing slash（`/stories/otto-shy-moon/`） |
| 首次部署超 10 分钟 | Pages 单次部署上传有 25k 文件上限（本次约 6k 文件，正常应在 3 分钟内） |
