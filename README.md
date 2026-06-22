# AI 技术洞察报告工具

这是一个面向 AI 技术与软件工程方向的本地洞察工具系统。它可以从 RSS 网站源、arXiv、Hacker News 等渠道采集信息，按主题聚合、去重、评分、生成洞察报告，并通过浏览器界面完成数据源、查询词、模型 API 和邮件等配置。

项目默认在本地运行，配置保存在项目根目录的 `.env` 文件中。用户可以使用自己的模型 API Key，也可以只运行洞察系统中的本地规则能力。

## 核心能力

- 本地 Web 界面：提供“洞察系统”和“配置中心”两个主要页面。
- 可配置数据源：支持自定义 RSS 网站数据源，并可映射到洞察系统的来源类型。
- 统一查询范围：RSS、arXiv、Hacker News 共用同一组查询词，便于围绕固定技术主题持续采集。
- 洞察系统：将文章清洗、去重、聚类成事件，计算新颖度、可信度、影响力和相关度评分。
- 中文化展示：事件卡片、概述、报告、预警和来源健康信息面向中文用户展示。
- 专题深挖：可针对单个事件生成结构化分析，展示证据来源和工程影响。
- 报告导出：最新系统报告可以导出为独立 HTML 文件，方便分享。
- 配置中心：支持在网页中维护数据源、采集范围、模型 API、SMTP 邮件等配置。
- 可选模型增强：填写模型 API Key 后，可使用兼容 Anthropic/Claude 风格接口生成更完整的 HTML 摘要报告。
- 本地存储：洞察事件、报告、反馈、来源健康等数据存入 SQLite。

## 项目结构

```text
src/
  web.py                 # Flask Web 界面与配置入口
  config.py              # .env 配置读取、保存与默认数据源
  main.py                # 传统 HTML 报告生成入口
  sources/               # RSS、arXiv、Hacker News 采集
  llm/                   # 模型 API 摘要生成
  mailer/                # HTML 模板与邮件发送

insight_system/
  pipeline.py            # 洞察流水线：采集 -> 去重 -> 聚类 -> 评分 -> 报告
  db/                    # SQLite 数据库与迁移
  clustering/            # URL 归一化、去重、事件聚类
  scoring/               # 洞察评分和信号提取
  topics/                # AI for 软件工程主题分类
  reports/               # 系统报告生成
  deep_dive/             # 专题深挖
  alerts/                # 本地预警
  tests/                 # 单元测试
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 准备配置

复制示例配置：

```bash
copy .env.example .env
```

macOS/Linux 可使用：

```bash
cp .env.example .env
```

然后在 `.env` 中填写自己的配置。模型 API Key 不是运行洞察系统的硬性要求；如果只使用本地规则能力，可以先留空。

### 3. 启动网页工具

```bash
python -m flask --app src.web run --host 127.0.0.1 --port 5000
```

Windows 也可以双击：

```bat
web.bat
```

浏览器访问：

```text
http://127.0.0.1:5000
```

## 网页功能说明

### 洞察系统

洞察系统页面用于查看当前本地洞察库中的事件、报告、预警和来源健康状态。

你可以在这里：

- 刷新洞察库，从启用的数据源中采集新信息。
- 浏览 AI 技术事件卡片，查看评分、主题、来源证据和发布时间。
- 按关键词、主题、等级筛选事件。
- 对事件执行“专题深挖”。
- 标记事件为有用、噪音或继续跟踪。
- 查看最新系统报告，并导出为 HTML 文件。
- 查看来源健康与本地预警。

### 配置中心

配置中心用于维护工具的本地运行参数。

你可以在这里：

- 启用或停用 RSS、arXiv、Hacker News。
- 配置统一查询词。
- 调整采集回溯天数、单栏目上限、总新闻上限。
- 逐行维护 RSS 网站数据源。
- 指定 RSS 是否进入洞察系统，以及映射的来源类型。
- 配置 arXiv 分类和 Hacker News 采集阈值。
- 配置自己的模型 API Key、Base URL 和模型名称。
- 配置 SMTP 邮件发送参数。

## 配置项

| 配置 | 说明 |
| --- | --- |
| `MODEL_API_KEY` / `ANTHROPIC_API_KEY` | 模型 API Key。生成模型增强 HTML 报告时需要；本地规则洞察可留空。 |
| `MODEL_BASE_URL` / `ANTHROPIC_BASE_URL` | 兼容 Anthropic/Claude 风格接口的 API Base URL，可选。 |
| `MODEL_NAME` / `CLAUDE_MODEL` | 模型名称。 |
| `ENABLE_RSS` | 是否启用 RSS 网站数据源。 |
| `ENABLE_ARXIV` | 是否启用 arXiv 论文源。 |
| `ENABLE_HACKERNEWS` | 是否启用 Hacker News 社区源。 |
| `SEARCH_QUERIES` | 全局查询词 JSON，RSS、arXiv、Hacker News 共用。 |
| `RSS_FEEDS` | RSS 网站数据源 JSON，可在网页中维护。 |
| `ARXIV_CATEGORIES` | arXiv 分类 JSON。 |
| `DAYS_BACK` | 采集回溯天数。 |
| `MAX_NEWS_PER_CATEGORY` | 生成模型增强报告时每个栏目最多保留的条数。 |
| `MAX_TOTAL_NEWS` | 发送给模型前的新闻总数上限。 |
| `SMTP_HOST` / `SMTP_PORT` | SMTP 服务器配置。 |
| `SMTP_USER` / `SMTP_PASSWORD` | SMTP 登录信息。 |
| `EMAIL_FROM` / `EMAIL_TO` | 发件人与收件人。 |

## 命令行入口

运行洞察系统 mock 流水线：

```bash
python -m insight_system.run_mock_pipeline
```

生成模型增强 HTML 报告：

```bash
python src/main.py
```

该入口会调用配置的模型 API，并将报告保存到：

```text
output/
```

## 测试

```bash
python -m unittest discover insight_system\tests
```

## 数据与安全

- `.env` 保存本地私有配置，不要提交到 GitHub。
- `.env.example` 只保留占位符，供其他用户复制后填写自己的配置。
- `data/` 中保存本地 SQLite 数据库。
- `output/` 中保存导出的 HTML 报告。
- `.gitignore` 已默认忽略 `.env`、`data/`、`output/`、日志文件和本地工具目录。

如果曾经把真实 API Key 写入本地 `.env`，开源前建议在对应服务商后台删除或重置旧 Key。
