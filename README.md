<div align="center">
  <img src="./icon-512.png" alt="HoK Global 查克制" width="88" height="88" />
  <h1>HoK Global 查克制</h1>
  <p>面向王者荣耀国际服（Honor of Kings Global · S17 Unbound）高分段 BP 场景的轻量级同位置克制速查工具，支持手机端单屏秒查、PWA 安装与 GitHub Actions 每日自动同步胜率。</p>
  <p>
    <a href="https://ggez-bot.github.io/hok-counters/"><strong>在线访问 → ggez-bot.github.io/hok-counters</strong></a>
  </p>
</div>

## 界面预览

### 手机端单屏秒查（主页 & 克制详情）

<div align="center">
  <table>
    <tr>
      <td align="center">
        <img src="./docs/preview-mobile-home.png" alt="手机端主页：拼音索引与五分路英雄网格" width="290" /><br />
        <sub><strong>主页</strong>：18 有效拼音首字母索引 + 5 列高密度头像网格</sub>
      </td>
      <td align="center">
        <img src="./docs/preview-mobile-detail.png" alt="手机端详情页：单屏展示优缺点、反制装备与Top 7克制" width="290" /><br />
        <sub><strong>详情页</strong>：S17 新英雄沈梦溪 + 三视图 Top 7 + 反制装备脚标</sub>
      </td>
    </tr>
  </table>
</div>

### 桌面端视图

<div align="center">
  <img src="./docs/preview-desktop.png" alt="桌面端主页视图" width="860" />
</div>

## 数据规模

| 指标 | 当前覆盖 |
| :--- | :--- |
| 当前版本 | **S17 Unbound**（含新英雄沈梦溪 / Meowsen 与夏侯惇、暃机制升级） |
| 收录英雄 / 分路条目 | **121** 名英雄 / **166** 个（英雄, 分路）条目（含 **42** 名摇摆英雄） |
| 五分路分布 | 对抗路 40 · 打野 44 · 中路 30 · 发育路 21 · 游走 31 |
| 数据口径 | HoK Global 高分段（Diamond+）五分路实时强度与胜率 |
| 装备库 | **20** 件核心反制装备（官方图标 + 二字简称 + 对位脚标） |

## 核心功能

- **零等待单屏速查**：手机端 5 列高密度头像网格 + 18 个有效拼音首字母快捷索引，BP 阶段点击任意英雄即可一屏看完所有信息。
- **三视图同位置克制 Top 7**：
  - **克 ta 优先级**：按机制克制分 + 当前高分段胜率 + 梯度动态综合排序，直接给出最优反制人选。
  - **克 ta 总胜率**：同一批反制英雄按国际服高分段胜率排序，兼顾版本强度。
  - **ta 克谁**：展示该英雄在当前分路最克制的 7 名同位置英雄，摇摆英雄按不同分路独立计算。
- **单行精简情报**：每个（英雄, 分路）均配有针对该分路的单行优点、弱点与克制思路说明，以及带对位脚标的反制装备简称。
- **摇摆位一键切换**：详情页支持直接切换摇摆英雄的其他分路（如典韦边/野、司空震边/野/射、元流之子(坦)边/野、貂蝉中/边、李信边/射、杨玉环中/野/辅、夏侯惇边/野/辅等）。
- **PWA 主屏应用**：支持 iOS / Android / 桌面端“添加到主屏幕”，独立全屏启动。

## 仓库结构

```text
.
├── index.html                        # 单文件响应式前端（含内嵌兜底数据与 PWA 配置）
├── data/counters.json                # 166 条分路克制、优缺点、胜率与反制装备数据
├── scripts/update_counters.py        # 抓取 HoK Global 五分路高分段胜率并重排克制优先级
├── .github/workflows/update-data.yml # GitHub Actions 每日定时更新与数据完整性校验
├── docs/preview-*.png                # 最新手机端与桌面端 UI 渲染预览图
├── manifest.json                     # PWA 应用清单
└── favicon.svg / *.png               # 站点图标与主屏应用图标
```

## 部署到 GitHub Pages（`ggez-bot/hok-counters`）

1. 解压压缩包，将全部文件上传提交到 `main` 分支。
2. 打开仓库 **Settings → Pages**，在 **Build and deployment** 下选择 **Deploy from a branch** → `main` / `/ (root)` 并保存。
3. 打开仓库 **Settings → Actions → General**，确认 **Workflow permissions** 已勾选 **Read and write permissions**，以允许每日定时任务自动提交更新后的 `data/counters.json`。
4. 部署完成后访问 `https://ggez-bot.github.io/hok-counters/`，建议在手机浏览器中选择“添加到主屏幕”获得最佳 BP 速查体验。
