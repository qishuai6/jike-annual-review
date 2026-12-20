# jike-annual-review

输入即刻个人主页链接（`web.okjike.com/u/<username>`）与目标年份，复用 `ego-browser` 登录态只读拉取全年动态，汇总核心指标、月度趋势、24 小时发帖节奏、常驻圈子、关键词、Top 高光时刻与时间线，生成 Apple 风格的移动端长图 HTML 并导出 `3x` 高清 PNG。

## 安装

```bash
npx -y skills add qishuai6/jike-annual-review -g --all
```

## 使用

安装后，直接贴出你的即刻主页链接：

> 帮我生成即刻 2026 年度报告移动端长图：https://web.okjike.com/u/<your-username>

## 运行依赖

- 支持 Agent Skills 的客户端
- `ego lite`（`ego-browser`），并已在浏览器内登录即刻网页版（`web.okjike.com`）
- Python 3（运行 `analyze_jike.py`）

## 隐私与边界

- 仅调用即刻只读接口（`users/profile`、`personalUpdate/single`），不修改账号数据。
- 所有抓取与渲染均在本地完成，不上传任何动态数据或登录凭证。
- 本仓库不包含任何个人数据、本地路径、评测样本或运行记录。

## 目录结构

```text
skills/jike-annual-review/
├── SKILL.md
├── scripts/
│   ├── fetch_jike.js
│   ├── analyze_jike.py
│   └── export_png.js
└── assets/
    └── template_mobile.html
```
