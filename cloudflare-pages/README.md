# 蓝海选品工作台 · Cloudflare Pages 云端版

本目录用于将「蓝海选品工作台（美国站 + 日本站）」发布到 **Cloudflare Pages**，带独立登录验证页面、定制选品背景图、D1 云端数据库与 KV 只读加速，同时**不影响本地 `启动蓝海选品.cmd` 的原有运行**。

## 架构概览

- **托管平台**：Cloudflare Pages (`blueocean-workbench.pages.dev`) + Advanced Mode `_worker.js`
- **登录鉴权**：PBKDF2-SHA256 密码哈希 + HMAC-SHA256 `HttpOnly; Secure; SameSite=Lax` 会话 Cookie；账号哈希与签名密钥仅存于 Cloudflare Pages 加密环境变量（`AUTH_USERS_JSON`、`SESSION_SECRET`），源码无明文密码
- **美国站数据**：只读工作库基线与历史查重词表压缩存放在 KV（`us:base.gz`、`us:history.gz`），可写状态（收藏、筛选规则、毛利测算、手动导入批次）持久化在 D1 `us_state` 表；307 张商品图优化为 WebP 走鉴权代理 `/api/image/<asin>`
- **日本站数据**：原 SQLite 8 张表完整托管在 Cloudflare D1（`blueocean-workbench-db`）
- **实时 Sorftime 查询**：云端版默认关闭，不上传本机 Sorftime 凭证；可在本地查完后用页面「导入数据」同步到云端

## 后续同步本地数据到云端

当你在本地更新了 `shared-direction-database-us-working.xlsx`、`dashboard/.local/workspace.json` 或 `shared-direction-database-jp-working.sqlite3` 后，在 PowerShell 中运行：

```powershell
powershell -ExecutionPolicy Bypass -File d:\选品脚本\10.5-脚本\cloudflare-pages\scripts\deploy.ps1
```

该脚本会自动完成：重新导出双站数据 → 打包并校验 `_worker.js` → 同步 KV 与 D1 → 发布最新静态资产与 Worker 到 Cloudflare Pages。
