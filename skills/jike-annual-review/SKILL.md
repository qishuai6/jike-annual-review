---
name: jike-annual-review
description: 输入即刻个人主页链接（web.okjike.com/u/<username>）与目标年份，复用 ego-browser 登录态拉取全年动态，汇总核心指标、月度趋势、24 小时发帖节奏、常驻圈子、关键词、Top 高光时刻与时间线，生成 Apple 风格的移动端长图 HTML 并导出 3x 高清 PNG。用户说「生成即刻年度报告」「即刻 2026」「做一份即刻年终总结长图」或贴出即刻主页链接要求做年度回顾时使用。
---

# jike-annual-review：即刻年度报告移动端长图

将用户的即刻主页链接与目标年份，转化为一份数据可复核、视觉接近 Apple 风格的移动端高清长图（默认 `430px` 逻辑宽度 × `3x` Retina = `1290px` 宽）。

## 前置依赖与边界

- **依赖**：目标电脑需已安装并登录 `ego lite`（`ego-browser`）与 `python3`。若 `ego-browser` 不在 `PATH`，先尝试 `~/.local/bin/ego-browser`；仍找不到时提示用户安装或登录 `ego lite`。
- **只读原则**：仅调用即刻只读接口（`users/profile`、`personalUpdate/single`），不发帖、不点赞、不修改账号资料。
- **不编造数据**：所有数字、日期、圈子名和原文摘录必须来自本次抓取的 JSON；数据不足或未登录时如实停止并提示用户登录。
- **跨电脑可迁移**：不写死本机路径或个人 `username`；所有中间文件写入当前任务的工作目录或临时目录。

## 输入

- **即刻主页 URL 或 `username`**（例如 `https://web.okjike.com/u/<UUID>`）。
- **目标年份**（可选，默认为当前本地年份，按 `UTC+8` 统计）。

## 执行流程

### 第 1 步：确认 `ego-browser` 可用

在运行任何浏览器脚本前，先执行：

```bash
ego-browser skill
```

按其输出确认当前版本 API（若 `ego-browser` 未加入 `PATH`，使用 `~/.local/bin/ego-browser`）。

### 第 2 步：分页拉取目标年份动态

使用 [scripts/fetch_jike.js](scripts/fetch_jike.js) 的逻辑，通过 `ego-browser nodejs` 打开用户主页并复用 `localStorage.JK_ACCESS_TOKEN` 分页请求 `personalUpdate/single`，直到非置顶动态早于目标年份前一年的 `12-20`（留出时区缓冲）。

将模板里的以下占位符替换为实际值后执行：

- `__TARGET_USERNAME__`：即刻 URL `/u/` 后面的 UUID。
- `__TARGET_YEAR__`：目标年份数字（例如 `2026`）。
- `__OUTPUT_JSON__`：输出 JSON 的绝对路径（如 `<workdir>/jike_<year>_raw.json`）。

检查输出：若返回 `error`（如 HTTP 401/403）或 `totalFetched === 0`，停止并提示用户在 `ego lite` 中登录即刻网页版后重试。抓取完成后记得调用 `task.finish({ keep: [] })` 关闭任务空间。

### 第 3 步：Python 聚合统计与生成报告数据

运行 [scripts/analyze_jike.py](scripts/analyze_jike.py)：

```bash
python3 scripts/analyze_jike.py \
  --input <workdir>/jike_<year>_raw.json \
  --year <year> \
  --output <workdir>/jike_<year>_stats.json
```

脚本按 `UTC+8` 计算并校验：
- 总动态数（原创 / 转发）、总字数、篇均字数、配图数。
- 总点赞、评论、转发、分享、赞数占历史总赞比例（如可获取）。
- 活跃天数、当前年份已过天数、最长连更天数及日期范围。
- 1–12 月动态数与获赞数。
- 0–23 小时分布（自动识别零发帖时段与早起峰值）。
- 工作日 vs 周末占比。
- 常驻圈子 Top 10。
- 默认关键词频次（可通过 `--keywords` 传自定义逗号分隔词表，或根据实际正文补充）。
- Top 6 高赞动态元数据与 Top 1 最高评论动态。

### 第 4 步：撰写人物文案并注入移动端模板

读取 `jike_<year>_stats.json` 和对应原始动态的完整内容，基于**真实原文**撰写简短、克制的中文文案字段（不要虚构或过度渲染）：
- `heroQuote`：1–2 句年度引语（优先引用置顶简介或年度代表性原话）。
- `personas`：3 条简短画像卡（作息画像 / 内容拐点 / 年度母题）。
- `topPosts`：Top 6 高光时刻的 `title`（标题/短句）与 `excerpt`（忠实于原文的 1–2 句摘录）。
- `timeline`：6–8 个真实年度节点（开年第一条、发文峰值月、爆款日、讨论最高日、获赞峰值月、最长连更、最新一条）。

把 [assets/template_mobile.html](assets/template_mobile.html) 复制到 `<workdir>/jike_<year>_mobile.html`，将其中的 `/*__JIKE_REPORT_DATA__*/null` 替换为最终 JSON 对象。

**排版检查点**：
- 保持单栏移动端布局，仅核心 KPI 使用 2×2 大字格。
- 若三项组合数字（如 `评论 / 分享 / 转发`）过长，适当缩小字号并保持 `white-space: nowrap`，避免单个数字换行。
- 所有时间、数字使用 `tabular-nums`。

### 第 5 步：导出 3× Retina 移动端长图 PNG

使用 [scripts/export_png.js](scripts/export_png.js) 的逻辑，通过 `ego-browser nodejs` 以 `430px` 宽度、`deviceScaleFactor: 3`、`mobile: true` 渲染 HTML，并按 `#poster` 实际高度截取完整 PNG（输出约 `1290px` 宽）：

- `__INPUT_HTML__`：`<workdir>/jike_<year>_mobile.html` 的绝对路径。
- `__OUTPUT_PNG__`：`<workdir>/jike_<year>_mobile.png` 的绝对路径。

导出完成后关闭浏览器任务空间，并用视觉/图片读取工具检查导出的 PNG，确认无截断、重叠或异常折行。

## 停止条件

- `ego lite` 未安装、未登录或接口返回 401/403 时停止并说明原因。
- 目标年份动态数为 0 时停止，不生成空报告。
- 生成并校验 PNG 后结束本轮，交付 PNG 与 HTML 路径及核心数据摘要。
