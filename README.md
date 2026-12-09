# HoK Global 同位置克制速查站

轻量级、手机端/网页端单屏秒查、支持 GitHub Actions 自动定时更新的王者荣耀国际服（Honor of Kings Global）同位置克制速查站。

## 部署到 GitHub Pages（`ggez-bot/hok-counters`）

1. 解压本压缩包，将全部文件（含 `.github/workflows/update-data.yml`、`scripts/update_counters.py`、`data/counters.json`、`index.html`、`README.md`）上传提交到 `main` 分支。
2. 打开仓库 **Settings → Pages**，在 **Build and deployment** 下选择 **Deploy from a branch** → `main` / `/ (root)` 并保存。
3. 打开仓库 **Settings → Actions → General**，确认 **Workflow permissions** 已勾选 **Read and write permissions**，这样每日定时任务才能自动提交更新后的 `data/counters.json`。
4. 部署完成后即可在手机或桌面浏览器访问 `https://ggez-bot.github.io/hok-counters/`（建议手机端“添加到主屏幕”，对局 BP 时 10 秒内即可完成切换与反制查询）。
