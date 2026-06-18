# AI 技术洞察周报

自动采集 Hacker News、arXiv 和自定义 RSS 网站源的 AI 技术资讯，调用 Claude 进行中文整理，并输出可在浏览器打开的 HTML 洞察报告。

## 功能

- 多源采集：Hacker News、arXiv、RSS 网站数据源
- Claude API 智能分类、去重、中文摘要
- 结构化 HTML 报告，保存到 `output/`，每条信息展示标准发布时间和来源校验状态
- 本地网页工具：查看报告、生成报告、配置所有运行参数
- 邮件发送：可在生成报告后通过 SMTP 发送

## 本地网页工具

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动网页工具

```bash
python -m flask --app src.web run --host 127.0.0.1 --port 5000
```

Windows 也可以双击：

```bat
web.bat
```

### 3. 打开浏览器

访问：

```text
http://127.0.0.1:5000
```

你可以在网页中完成：

- 在“报告预览”页直接阅读最新 2 份 HTML 报告
- 点击任意报告展开阅读，其他报告会自动折叠
- 开关 Hacker News、arXiv、RSS
- 维护统一查询词、逐条添加 RSS 网站数据源、编辑 arXiv 分类
- 在 RSS 网站数据源中配置是否进入洞察系统，并映射来源类型
- 设置回溯天数、单专栏数量、总新闻数量
- 在“配置中心”页配置自己的模型 API Key、Base URL、模型名称，本地保存到 `.env`
- 配置 SMTP 邮件服务器、发件人、收件人

配置会保存到项目根目录的 `.env` 文件。发布到 GitHub 前不要提交 `.env`，其他用户可以复制 `.env.example` 后填写自己的 API Key。

## 命令行生成

网页和命令行共享同一份 `.env` 配置。

```bash
python src/main.py
```

Windows 也可以双击：

```bat
run.bat
```

报告会保存到：

```text
output/
```

## 关键配置

| 配置 | 说明 |
| --- | --- |
| `MODEL_API_KEY` / `ANTHROPIC_API_KEY` | 模型 API Key，生成 HTML 周报时必填 |
| `MODEL_BASE_URL` / `ANTHROPIC_BASE_URL` | 兼容 Anthropic/Claude 风格接口的 API Base URL，可选 |
| `MODEL_NAME` / `CLAUDE_MODEL` | 模型名称 |
| `SMTP_HOST` / `SMTP_PORT` | SMTP 服务器 |
| `SMTP_USER` / `SMTP_PASSWORD` | SMTP 登录信息 |
| `EMAIL_FROM` / `EMAIL_TO` | 发件人和收件人 |
| `DAYS_BACK` | 新闻回溯天数 |
| `MAX_NEWS_PER_CATEGORY` | 每个专栏最多保留条数 |
| `MAX_TOTAL_NEWS` | 发送给 Claude 前的新闻总数上限 |
| `SEARCH_QUERIES` | 全局查询词 JSON，Hacker News、RSS、arXiv 共用 |
| `RSS_FEEDS` | RSS 网站数据源 JSON |
| `ARXIV_CATEGORIES` | arXiv 分类 JSON |

这些配置都可以直接在网页工具中编辑。

## AI for SE 洞察系统 MVP

本项目新增了 `insight_system/` 初始版本，用本地规则和 mock 数据跑通“采集 -> 去重/聚类 -> 评分 -> 趋势 -> 报告 -> 检索/深挖/预警”的主链路，不依赖真实 LLM。

运行样例 pipeline：

```bash
python -m insight_system.run_mock_pipeline
```

运行测试：

```bash
python -m unittest discover insight_system\tests
```

默认会使用 `insight_system/mock_articles.json` 作为输入，并在 `data/insights.db` 中创建 SQLite 数据库。
