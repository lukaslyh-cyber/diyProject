# AI for 软件工程 / AI for 研发工程技术洞察系统：Codex 实现规格文档（MVP 初始版）

> 本文档用于指导 Codex 在现有本地技术洞察小工具基础上，实现一个轻量级、可运行、可扩展的「AI for 软件工程 / AI for 研发工程技术洞察系统」。
>
> 系统目标不是做一个泛科技新闻阅读器，而是做一个本地运行的技术雷达：持续跟踪 AI 如何改变软件研发流程，并把分散信息整理成可信、可追溯、可评分、可检索、可继续深挖的洞察。

---

## 0. 项目背景

当前系统已经具备基础能力：

- 有前端 UI。
- 用户可以一键刷新洞察报告。
- 用户可以自定义网站源。
- 用户可以刷新洞察关键词库。
- 用户可以配置时间周期。
- 系统面向本地运行场景。
- 系统主要关注：
  - AI for Software Engineering
  - AI for R&D Engineering
  - AI Coding
  - Coding Agent
  - AI Testing
  - AI Code Review
  - AI DevOps / CI/CD
  - AI Requirement Engineering
  - AI IDE / Developer Tools
  - Agentic Software Engineering

本次需要补全 10 个能力维度，但作为初始版本，要求：

- 不要做得太复杂。
- 不要引入过重架构。
- 优先用 SQLite。
- 优先规则系统。
- LLM 只做总结、解释、深挖，不要让 LLM 直接控制核心评分和聚类。
- 每个模块都要能单独运行、测试、替换。
- 先完成一个稳定 MVP，再考虑高级功能。

---

## 1. 初始版本总体目标

初始版本的核心目标：

```text
输入：一批文章 / 网页 / 技术博客 / 官方更新 / GitHub 项目 / 论文摘要
处理：清洗、去重、聚类、归类、评分、生成洞察
输出：事件卡片 + 洞察报告 + 证据链 + 趋势对比 + 本地检索
```

MVP 的最小闭环：

```text
用户点击刷新
  ↓
抓取配置的网站源
  ↓
清洗正文与元数据
  ↓
去重与事件聚类
  ↓
按主题知识图谱归类
  ↓
为每个事件计算洞察评分
  ↓
生成事件卡片
  ↓
生成报告
  ↓
用户反馈：有用 / 噪声 / 继续跟踪
```

---

## 2. 本次要实现的 10 个能力维度

需要补全以下 10 个维度：

1. 每条洞察附带来源引用和证据链
2. 相似内容自动去重和事件聚类
3. 洞察评分机制：新颖性、可信度、影响力、相关度
4. 跨周期趋势对比：本周 vs 上周、本月 vs 上月
5. 主题知识图谱，而不是单纯关键词库
6. 来源质量评分和来源健康监控
7. 用户反馈闭环：有用 / 噪声 / 继续跟踪
8. 本地知识库与历史报告检索
9. 专题深挖按钮：从一条洞察生成深度分析
10. 预警机制：重要变化主动提醒

---

## 3. 技术栈建议

初始版本推荐：

```text
语言：Python
后端：FastAPI，可选；如果现有系统已有后端，则优先集成现有后端
数据库：SQLite
ORM：SQLModel 或 SQLAlchemy；也可以直接 sqlite3
任务调度：APScheduler 或简单手动刷新
正文抽取：trafilatura / readability-lxml / BeautifulSoup
相似度计算：轻量 embedding + cosine similarity；MVP 可先 mock embedder
向量存储：MVP 阶段直接存在 SQLite，使用内存计算相似度
配置文件：YAML 或 JSON
前端：复用现有 UI
```

不建议初始版本引入：

```text
PostgreSQL
复杂向量数据库
复杂知识图数据库
分布式任务队列
多用户权限系统
HDBSCAN 等复杂聚类
复杂在线学习系统
```

---

## 4. 推荐项目结构

请 Codex 尽量按以下结构实现。如果现有项目已有结构，请在不破坏原结构的前提下适配。

```text
insight_system/
  __init__.py

  config/
    default_config.yaml

  db/
    database.py
    migrations.py

  models/
    article.py
    event.py
    source.py
    topic.py
    score.py
    feedback.py
    alert.py
    report.py

  ingestion/
    crawler.py
    cleaner.py
    metadata_extractor.py

  evidence/
    evidence_builder.py
    citation_builder.py

  clustering/
    url_normalizer.py
    deduplicator.py
    embedder.py
    event_clusterer.py

  scoring/
    signal_extractor.py
    scorer.py

  trends/
    trend_analyzer.py

  topics/
    topic_graph.py
    topic_classifier.py

  sources/
    source_health.py
    source_quality.py

  feedback/
    feedback_service.py

  knowledge_base/
    search_index.py
    report_repository.py

  deep_dive/
    deep_dive_service.py

  alerts/
    alert_engine.py

  reports/
    report_generator.py

  api/
    routes.py

  tests/
    test_deduplicator.py
    test_event_clusterer.py
    test_scorer.py
    test_trend_analyzer.py
    test_topic_classifier.py
    test_source_health.py
    test_feedback_service.py
    test_knowledge_search.py
    test_alert_engine.py
```

---

## 5. 数据库设计

使用 SQLite。数据库文件默认：

```text
data/insights.db
```

程序启动时如果数据库不存在，应自动创建。

---

### 5.1 articles 表

保存原始文章与清洗后的内容。

```sql
CREATE TABLE IF NOT EXISTS articles (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    normalized_url TEXT NOT NULL,
    source_id TEXT,
    source_name TEXT,
    source_type TEXT,
    published_at TEXT,
    fetched_at TEXT NOT NULL,
    content TEXT,
    summary TEXT,
    content_hash TEXT,
    language TEXT,
    topic TEXT,
    subtopic TEXT,
    entities_json TEXT,
    keywords_json TEXT,
    embedding_json TEXT,
    dedup_group_id TEXT,
    event_id TEXT,
    is_duplicate INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
```

---

### 5.2 events 表

保存聚类后的事件。

```sql
CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    summary TEXT,
    topic TEXT,
    subtopic TEXT,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    main_entities_json TEXT,
    main_keywords_json TEXT,
    center_embedding_json TEXT,
    article_count INTEGER DEFAULT 0,
    source_count INTEGER DEFAULT 0,
    primary_article_id TEXT,
    engineering_stage TEXT,
    automation_level TEXT,

    novelty_score REAL,
    credibility_score REAL,
    impact_score REAL,
    relevance_score REAL,
    total_score REAL,
    grade TEXT,
    score_reason TEXT,
    scored_at TEXT,

    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
```

---

### 5.3 event_articles 表

保存文章与事件的关系。

```sql
CREATE TABLE IF NOT EXISTS event_articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL,
    article_id TEXT NOT NULL,
    relation_type TEXT,
    similarity_score REAL,
    is_primary_source INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);
```

relation_type 可选：

```text
primary
official
related
community_discussion
developer_test
duplicate
```

---

### 5.4 sources 表

保存来源配置与质量状态。

```sql
CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    source_type TEXT NOT NULL,
    trust_score REAL DEFAULT 50,
    enabled INTEGER DEFAULT 1,
    fetch_interval_hours INTEGER DEFAULT 24,
    last_fetched_at TEXT,
    last_success_at TEXT,
    last_error TEXT,
    success_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 0,
    avg_fetch_latency_ms REAL,
    health_status TEXT DEFAULT 'unknown',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
```

source_type 建议：

```text
official_blog
official_docs
github_release
github_repo
paper
benchmark
developer_blog
tech_media
community
social_media
unknown
content_farm
```

---

### 5.5 topics 表

保存主题知识图谱中的主题节点。

```sql
CREATE TABLE IF NOT EXISTS topics (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    parent_id TEXT,
    level INTEGER NOT NULL,
    weight REAL DEFAULT 1.0,
    description TEXT,
    enabled INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
```

---

### 5.6 topic_keywords 表

保存主题的关键词和别名。

```sql
CREATE TABLE IF NOT EXISTS topic_keywords (
    id TEXT PRIMARY KEY,
    topic_id TEXT NOT NULL,
    keyword TEXT NOT NULL,
    alias TEXT,
    weight REAL DEFAULT 1.0,
    created_at TEXT NOT NULL
);
```

---

### 5.7 event_score_details 表

保存评分明细。

```sql
CREATE TABLE IF NOT EXISTS event_score_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL,
    dimension TEXT NOT NULL,
    score REAL NOT NULL,
    signals_json TEXT NOT NULL,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL
);
```

dimension 可选：

```text
novelty
credibility
impact
relevance
```

---

### 5.8 user_feedback 表

保存用户反馈。

```sql
CREATE TABLE IF NOT EXISTS user_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    feedback_type TEXT NOT NULL,
    note TEXT,
    created_at TEXT NOT NULL
);
```

target_type 可选：

```text
article
event
report
source
topic
```

feedback_type 可选：

```text
useful
noise
track
ignore
deep_dive
```

---

### 5.9 reports 表

保存历史报告。

```sql
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    period_type TEXT NOT NULL,
    period_start TEXT NOT NULL,
    period_end TEXT NOT NULL,
    content_markdown TEXT NOT NULL,
    summary TEXT,
    top_events_json TEXT,
    created_at TEXT NOT NULL
);
```

period_type 可选：

```text
daily
weekly
monthly
custom
```

---

### 5.10 alerts 表

保存预警记录。

```sql
CREATE TABLE IF NOT EXISTS alerts (
    id TEXT PRIMARY KEY,
    event_id TEXT,
    alert_type TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    severity TEXT NOT NULL,
    status TEXT DEFAULT 'new',
    created_at TEXT NOT NULL
);
```

alert_type 可选：

```text
high_score_event
topic_spike
official_source_update
source_failure
tracked_event_update
```

severity 可选：

```text
low
medium
high
critical
```

---

## 6. 能力 1：每条洞察附带来源引用和证据链

### 6.1 目标

每条洞察不只是给结论，还必须能回答：

```text
这个判断来自哪里？
哪些来源支持它？
哪个是主来源？
有没有官方来源？
有没有多源验证？
有哪些不确定性？
```

---

### 6.2 MVP 实现

实现 `EvidenceBuilder`：

```python
class EvidenceBuilder:
    def build_event_evidence(self, event: Event, articles: list[Article]) -> dict:
        ...
```

输出结构：

```json
{
  "event_id": "event_001",
  "primary_source": {
    "article_id": "article_001",
    "title": "...",
    "url": "...",
    "source_name": "GitHub Blog",
    "source_type": "official_blog"
  },
  "supporting_sources": [
    {
      "article_id": "article_002",
      "title": "...",
      "url": "...",
      "source_name": "The Verge",
      "source_type": "tech_media"
    }
  ],
  "evidence_summary": "该事件由官方博客首次发布，并被多个开发者社区讨论。",
  "source_count": 4,
  "has_official_source": true,
  "has_primary_evidence": true
}
```

---

### 6.3 主来源选择规则

按优先级选择 primary_source：

```text
official_docs
official_blog
github_release
github_repo
paper
benchmark
developer_blog
tech_media
community
social_media
unknown
```

如果同级来源有多个，选择发布时间最早的。

---

### 6.4 引用格式

报告中每条事件显示：

```markdown
### 事件标题

**洞察结论**：...

**证据链**：
- 主来源：[GitHub Blog - Title](url)
- 相关来源：[Developer Blog - Title](url)
- 相关来源：[Hacker News Discussion](url)

**系统判断**：
- 官方来源：是
- 独立来源数：4
- 可信度：高
```

---

### 6.5 初始版本不做

MVP 不需要：

```text
网页快照比对
复杂引用片段抽取
PDF 解析
引用自动高亮
事实一致性检测
```

---

## 7. 能力 2：相似内容自动去重和事件聚类

### 7.1 目标

把“文章列表”变成“事件列表”。

同一事件的多个来源应该合并展示，而不是重复出现在报告里。

---

### 7.2 处理流程

```text
新文章进入
  ↓
URL 标准化
  ↓
content_hash 硬去重
  ↓
title + summary embedding
  ↓
近似重复判断
  ↓
事件聚类
  ↓
更新事件中心向量与文章数量
```

---

### 7.3 MVP 去重规则

实现 `Deduplicator`：

```python
class Deduplicator:
    def is_duplicate(self, article: Article, existing_articles: list[Article]) -> tuple[bool, str | None, float]:
        ...
```

规则：

```text
normalized_url 相同：重复
content_hash 相同：重复
title 完全相同且发布时间接近：重复
embedding similarity >= 0.92：近似重复
```

---

### 7.4 MVP 事件聚类规则

实现 `EventClusterer`：

```python
class EventClusterer:
    def assign_article_to_event(self, article: Article, candidate_events: list[Event]) -> tuple[str, float]:
        ...
```

规则：

```text
只与最近 7 天内的事件比较。
如果 article_embedding 和 event.center_embedding similarity >= 0.78，则加入该事件。
如果没有匹配事件，则创建新事件。
```

---

### 7.5 事件中心向量更新

简单平均：

```text
new_center = average(all_article_embeddings_in_event)
```

---

### 7.6 初始版本不做

MVP 不需要：

```text
HDBSCAN
复杂图聚类
跨语言聚类
大规模向量库
复杂事件演化链
```

---

## 8. 能力 3：洞察评分机制

### 8.1 目标

每个事件从四个维度打分：

```text
新颖性 novelty_score
可信度 credibility_score
影响力 impact_score
相关度 relevance_score
```

总分：

```text
total_score =
  0.25 * novelty_score
+ 0.25 * credibility_score
+ 0.30 * impact_score
+ 0.20 * relevance_score
```

等级：

```text
S: 85-100  必须关注
A: 70-84   值得跟踪
B: 55-69   背景了解
C: 40-54   低优先级
D: 0-39    噪声或暂不关注
```

---

### 8.2 新颖性

新颖性判断：

```text
这是不是一个新的变化？
```

MVP 信号：

```text
days_since_first_seen
historical_similar_event_count
has_new_product_or_version
has_new_capability
has_stage_transition
```

---

### 8.3 可信度

可信度判断：

```text
这个信息靠不靠谱？
```

MVP 信号：

```text
source_type
source_trust_score
has_official_source
has_primary_evidence
independent_source_count
hype_penalty
```

默认来源可信度：

```python
DEFAULT_SOURCE_TRUST = {
    "official_blog": 95,
    "official_docs": 95,
    "github_release": 90,
    "github_repo": 88,
    "paper": 82,
    "benchmark": 82,
    "developer_blog": 72,
    "tech_media": 65,
    "community": 55,
    "social_media": 45,
    "unknown": 40,
    "content_farm": 20,
}
```

---

### 8.4 影响力

影响力判断：

```text
这个事件可能多大程度改变研发流程？
```

研发流程：

```text
需求 -> 设计 -> 编码 -> 测试 -> 评审 -> 构建 -> 发布 -> 运维 -> 反馈
```

自动化等级：

```text
L1: 信息辅助
L2: 局部任务自动化
L3: 流程节点自动化
L4: 跨流程协同
L5: 研发闭环代理
```

工程阶段：

```text
discussion
research
demo
open_source
product_feature
platform_feature
enterprise_flow
```

---

### 8.5 相关度

相关度判断：

```text
是否匹配 AI for 软件工程 / AI for 研发工程？
```

核心主题：

```text
AI Coding
Coding Agent
Agentic Software Engineering
AI Testing
AI Code Review
AI DevOps
CI/CD Automation
AI Requirement Engineering
AI IDE
Developer Tools
Software Engineering Benchmark
MCP
```

通用 AI 新闻默认不应高相关，除非明确涉及：

```text
代码能力
SWE-bench
HumanEval
repo-level context
tool use
IDE integration
test generation
bug fixing
PR review
CI/CD
developer workflow
软件工程
研发流程
```

---

### 8.6 初始版本不做

MVP 不需要：

```text
让 LLM 直接打分
复杂机器学习排序模型
用户个性化学习排序
```

---

## 9. 能力 4：跨周期趋势对比

### 9.1 目标

报告不仅告诉用户本周期有什么，还要告诉用户：

```text
本周相比上周，哪些主题升温？
本月相比上月，哪些方向更值得关注？
哪些事件是新增？
哪些主题热度下降？
```

---

### 9.2 MVP 指标

实现 `TrendAnalyzer`：

```python
class TrendAnalyzer:
    def compare_periods(self, current_start, current_end, previous_start, previous_end) -> dict:
        ...
```

指标：

```text
event_count
article_count
avg_total_score
s_or_a_event_count
topic_event_count
topic_score_sum
new_topic_count
continued_event_count
```

---

### 9.3 输出结构

```json
{
  "period": "weekly",
  "current": {
    "start": "2026-06-10",
    "end": "2026-06-17"
  },
  "previous": {
    "start": "2026-06-03",
    "end": "2026-06-10"
  },
  "topic_changes": [
    {
      "topic": "AI Testing",
      "current_event_count": 8,
      "previous_event_count": 3,
      "change_rate": 1.67,
      "trend": "rising"
    }
  ],
  "summary": "AI Testing 本周明显升温，新增多个与测试生成和 Agentic Verification 相关事件。"
}
```

---

### 9.4 趋势判断规则

```text
change_rate >= 0.5：rising
-0.3 < change_rate < 0.5：stable
change_rate <= -0.3：falling
```

如果 previous_event_count 为 0 且 current_event_count > 0：

```text
trend = new
```

---

### 9.5 初始版本不做

MVP 不需要：

```text
复杂时间序列预测
异常检测模型
多维趋势图谱
自动生成复杂可视化
```

---

## 10. 能力 5：主题知识图谱

### 10.1 目标

不要只用关键词库，而是用一个轻量主题树，让系统知道：

```text
AI Testing 属于 AI for Software Engineering
Coding Agent 属于 Agentic Software Engineering
CI failure analysis 属于 AI DevOps
```

---

### 10.2 MVP 主题树

初始化以下主题：

```text
AI for Software Engineering
├─ AI Coding
│  ├─ Code Generation
│  ├─ Repo-level Coding
│  └─ Coding Agent
│
├─ Agentic Software Engineering
│  ├─ Task-level Coding Agent
│  ├─ Multi-agent Development
│  └─ Agent Workflow
│
├─ AI Testing
│  ├─ Unit Test Generation
│  ├─ E2E Test Generation
│  ├─ Regression Testing
│  └─ Agentic Verification
│
├─ AI Code Review
│  ├─ PR Review
│  ├─ Static Analysis
│  └─ Security Review
│
├─ AI DevOps
│  ├─ CI Failure Analysis
│  ├─ Build Fixing
│  └─ Deployment Risk Analysis
│
├─ AI Requirement Engineering
│  ├─ Requirement Parsing
│  ├─ Requirement-to-Code
│  └─ Requirement-to-Test
│
├─ AI IDE / Developer Tools
│  ├─ IDE Agent
│  ├─ Tool Use
│  ├─ MCP
│  └─ Repo Context Management
│
└─ Evaluation / Benchmark
   ├─ SWE-bench
   ├─ HumanEval
   ├─ Coding Agent Evaluation
   └─ Testing Benchmark
```

---

### 10.3 主题分类

实现 `TopicClassifier`：

```python
class TopicClassifier:
    def classify(self, title: str, summary: str, keywords: list[str], entities: list[str]) -> tuple[str, str, float]:
        ...
```

MVP 使用规则：

```text
关键词命中
实体命中
标题/摘要命中
```

返回：

```text
topic
subtopic
confidence
```

---

### 10.4 初始版本不做

MVP 不需要：

```text
真实图数据库
复杂 ontology
LLM 自动生成知识图谱
动态图谱演化
```

---

## 11. 能力 6：来源质量评分和来源健康监控

### 11.1 目标

系统需要知道：

```text
哪些来源可信？
哪些来源经常抓取失败？
哪些来源噪声多？
哪些来源值得优先引用？
```

---

### 11.2 来源质量评分

实现 `SourceQualityService`。

每个 source 有：

```text
trust_score
signal_score
noise_score
health_score
overall_source_score
```

MVP 简化：

```text
overall_source_score =
  0.5 * trust_score
+ 0.3 * health_score
+ 0.2 * signal_score
- 0.2 * noise_score
```

---

### 11.3 来源健康监控

实现 `SourceHealthMonitor`。

记录：

```text
last_fetched_at
last_success_at
last_error
success_count
failure_count
avg_fetch_latency_ms
health_status
```

health_status：

```text
healthy
degraded
failed
unknown
```

规则：

```text
最近一次成功且 failure_count 较低：healthy
连续失败 2 次：degraded
连续失败 5 次：failed
从未抓取：unknown
```

---

### 11.4 初始版本不做

MVP 不需要：

```text
复杂站点质量学习
自动屏蔽来源
自动反爬策略
代理池
```

---

## 12. 能力 7：用户反馈闭环

### 12.1 目标

用户可以对事件或洞察反馈：

```text
有用
噪声
继续跟踪
忽略
深度分析
```

系统根据反馈做轻量调整。

---

### 12.2 MVP 实现

实现 `FeedbackService`：

```python
class FeedbackService:
    def add_feedback(self, target_type: str, target_id: str, feedback_type: str, note: str | None = None) -> None:
        ...

    def get_feedback_summary(self, target_type: str, target_id: str) -> dict:
        ...
```

---

### 12.3 反馈如何影响系统

初始版本只做轻量影响：

```text
useful：报告中可显示“用户标记有用”
noise：后续同类事件降低 5 分
track：加入继续跟踪列表
ignore：后续报告默认不展示
deep_dive：触发专题深挖
```

不要做复杂在线学习。

---

### 12.4 初始版本不做

MVP 不需要：

```text
个性化推荐模型
强化学习
复杂用户画像
多用户反馈聚合
```

---

## 13. 能力 8：本地知识库与历史报告检索

### 13.1 目标

用户可以查询历史：

```text
过去三个月 AI Testing 有哪些变化？
最近有哪些 Coding Agent 事件？
上个月哪些事件被评为 S 级？
某个工具是否持续出现？
```

---

### 13.2 MVP 实现

实现 `KnowledgeSearchService`。

第一版使用 SQLite 查询即可，不强制向量检索。

支持：

```text
按关键词搜索 articles/events/reports
按 topic 搜索
按 grade 搜索
按时间范围搜索
按 source 搜索
```

---

### 13.3 查询接口

```python
class KnowledgeSearchService:
    def search_events(
        self,
        query: str | None = None,
        topic: str | None = None,
        grade: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 20,
    ) -> list[Event]:
        ...

    def search_reports(
        self,
        query: str | None = None,
        period_type: str | None = None,
        limit: int = 10,
    ) -> list[Report]:
        ...
```

---

### 13.4 初始版本不做

MVP 不需要：

```text
复杂 RAG
全文向量搜索
语义问答
多轮对话检索
```

可以后续再加。

---

## 14. 能力 9：专题深挖按钮

### 14.1 目标

用户看到某条洞察后，可以点击：

```text
生成深度分析
```

系统围绕该事件生成专题报告。

---

### 14.2 MVP 深挖内容结构

实现 `DeepDiveService`：

```python
class DeepDiveService:
    def generate_deep_dive(self, event_id: str) -> str:
        ...
```

输出 Markdown：

```markdown
# 专题深挖：事件标题

## 1. 事件概述

## 2. 关键事实

## 3. 证据链

## 4. 与 AI for 软件工程的关系

## 5. 对研发流程的影响

## 6. 相关工具 / 公司 / 产品

## 7. 不确定性

## 8. 后续观察指标

## 9. 建议行动
```

---

### 14.3 LLM 使用方式

MVP 可以预留 LLM 接口：

```python
class LLMClient:
    def generate(self, prompt: str) -> str:
        ...
```

如果没有真实 LLM，先用模板生成。

不要让 LLM 编造来源。

深挖必须基于：

```text
event
articles
evidence
score_details
historical related events
```

---

### 14.4 初始版本不做

MVP 不需要：

```text
自动生成 PPT
复杂竞品矩阵
自动绘图
长文多轮研究
```

---

## 15. 能力 10：预警机制

### 15.1 目标

当出现重要变化时，系统生成本地预警。

预警不一定要推送到手机或 IM。MVP 只需要在系统内显示即可。

---

### 15.2 MVP 预警规则

实现 `AlertEngine`。

触发规则：

```text
S 级事件：生成 high_score_event 预警
A 级以上且 topic 是用户重点关注：生成 tracked_topic_event 预警
官方来源出现新事件：生成 official_source_update 预警
某主题本周事件数量相比上周增长 >= 50%：生成 topic_spike 预警
用户 track 的事件有新文章加入：生成 tracked_event_update 预警
某来源连续失败 5 次：生成 source_failure 预警
```

---

### 15.3 预警对象

```python
class AlertEngine:
    def evaluate_event(self, event: Event) -> list[Alert]:
        ...

    def evaluate_trends(self, trend_result: dict) -> list[Alert]:
        ...

    def evaluate_source_health(self, source: Source) -> list[Alert]:
        ...
```

---

### 15.4 初始版本不做

MVP 不需要：

```text
邮件推送
飞书/钉钉推送
手机通知
复杂订阅规则
自然语言预警配置
```

---

## 16. 报告生成

### 16.1 报告结构

实现 `ReportGenerator`。

输出 Markdown：

```markdown
# AI for 软件工程技术洞察报告

## 1. 本期摘要

## 2. 重点洞察

### 2.1 S 级事件

### 2.2 A 级事件

## 3. 趋势变化

### 本周 vs 上周

### 本月 vs 上月

## 4. 主题分布

## 5. 重点事件卡片

## 6. 来源质量概览

## 7. 继续跟踪列表

## 8. 本期预警

## 9. 附录：全部事件与来源
```

---

### 16.2 事件卡片格式

```markdown
### 事件：GitHub Copilot 增强 Coding Agent 能力

**等级**：S  
**总分**：88  
**主题**：Coding Agent / Agentic Software Engineering  
**首次发现**：2026-06-12  
**最近更新**：2026-06-16  

**洞察结论**：  
GitHub Copilot 正在从代码补全工具向任务级研发代理演进，开始覆盖 issue 理解、代码修改、测试和 PR 流程。

**评分解释**：
- 新颖性：82。出现新的任务级 Coding Agent 能力。
- 可信度：92。来自官方来源，并有多个独立来源跟进。
- 影响力：88。覆盖编码、测试、评审和构建流程。
- 相关度：91。高度匹配 AI for 软件工程和研发工程自动化主题。

**证据链**：
- 主来源：[GitHub Blog - ...](url)
- 相关来源：[Developer Blog - ...](url)
- 相关来源：[Community Discussion - ...](url)

**不确定性**：
- 企业级落地效果仍依赖代码库权限、CI 质量和工程规范。

**建议动作**：
- 加入继续跟踪。
- 后续关注企业落地案例、测试生成能力、CI 接入能力。
```

---

## 17. 配置文件示例

创建：

```text
insight_system/config/default_config.yaml
```

内容：

```yaml
database:
  path: "data/insights.db"

clustering:
  event_time_window_days: 7
  duplicate_similarity_threshold: 0.92
  event_similarity_threshold: 0.78

scoring:
  weights:
    novelty: 0.25
    credibility: 0.25
    impact: 0.30
    relevance: 0.20

topics:
  core_topic_weights:
    AI Coding: 1.2
    Coding Agent: 1.3
    Agentic Software Engineering: 1.3
    AI Testing: 1.25
    AI Code Review: 1.2
    AI DevOps: 1.15
    CI/CD Automation: 1.1
    AI Requirement Engineering: 1.15
    AI IDE: 1.2
    Developer Tools: 1.0
    Software Engineering Benchmark: 1.0
    MCP: 0.9
    General AI Model: 0.5
    Funding News: 0.2

alerts:
  high_score_threshold: 85
  tracked_topic_score_threshold: 70
  topic_spike_change_rate: 0.5
  source_failure_threshold: 5
```

---

## 18. API 建议

如果项目使用 FastAPI，可以实现以下接口。

---

### 18.1 刷新洞察

```http
POST /api/insights/refresh
```

返回：

```json
{
  "status": "ok",
  "fetched_articles": 80,
  "new_articles": 52,
  "new_events": 18,
  "updated_events": 12,
  "alerts": 3
}
```

---

### 18.2 获取事件列表

```http
GET /api/events?grade=S&topic=AI%20Testing&limit=20
```

---

### 18.3 获取事件详情

```http
GET /api/events/{event_id}
```

返回：

```text
event
articles
evidence
score_details
feedback_summary
alerts
```

---

### 18.4 用户反馈

```http
POST /api/feedback
```

Body：

```json
{
  "target_type": "event",
  "target_id": "event_001",
  "feedback_type": "track",
  "note": "继续关注企业落地案例"
}
```

---

### 18.5 生成深挖

```http
POST /api/events/{event_id}/deep-dive
```

---

### 18.6 搜索历史

```http
GET /api/search/events?query=AI%20Testing&start_date=2026-05-01&end_date=2026-06-17
```

---

### 18.7 获取预警

```http
GET /api/alerts
```

---

## 19. 核心处理流水线

实现一个统一服务：

```python
class InsightPipeline:
    def refresh(self) -> RefreshResult:
        ...
```

流程：

```text
1. 读取启用的 sources
2. 抓取文章
3. 清洗正文
4. 抽取 metadata
5. URL/hash 去重
6. 主题分类
7. embedding 生成
8. 事件聚类
9. 构建证据链
10. 洞察评分
11. 趋势分析
12. 生成预警
13. 生成报告
14. 保存所有结果
```

初始版本中，抓取模块可以先接收 mock data 或本地 JSON，保证后续模块能跑通。

---

## 20. 测试要求

请至少实现以下单元测试。

---

### 20.1 去重测试

```text
相同 normalized_url 应识别为重复
相同 content_hash 应识别为重复
embedding similarity >= 0.92 应识别为近似重复
不同主题文章不应误判重复
```

---

### 20.2 聚类测试

```text
相似文章应加入已有事件
低相似文章应创建新事件
超过 7 天窗口的旧事件不应被匹配
事件 center_embedding 应更新
```

---

### 20.3 评分测试

```text
官方来源 + 多源验证 + 高相关主题应高分
社交媒体单一来源 + 标题党应低分
Coding Agent 事件应高相关
通用模型发布如果没有软件工程信息，相关度应较低
```

---

### 20.4 趋势测试

```text
本周 AI Testing 事件数高于上周 50%，应标记 rising
上周为 0，本周大于 0，应标记 new
事件数下降超过 30%，应标记 falling
```

---

### 20.5 主题分类测试

```text
包含 coding agent / issue / PR 的文章应归入 Coding Agent
包含 test generation / unit test 的文章应归入 AI Testing
包含 CI failure / build fix 的文章应归入 AI DevOps
```

---

### 20.6 来源健康测试

```text
连续失败 2 次：degraded
连续失败 5 次：failed
最近成功：healthy
```

---

### 20.7 用户反馈测试

```text
useful 反馈能保存
noise 反馈能保存
track 反馈能加入继续跟踪
ignore 反馈后报告默认不展示该事件
```

---

### 20.8 预警测试

```text
S 级事件应生成 high_score_event
官方来源新事件应生成 official_source_update
主题突增应生成 topic_spike
来源连续失败应生成 source_failure
```

---

## 21. 边界条件

所有模块必须处理：

```text
文章没有 summary
文章没有 published_at
source_type 为空
entities 为空
keywords 为空
embedding 为空
event 没有 engineering_stage
event 没有 automation_level
source 抓取失败
用户没有任何反馈
上一周期没有数据
报告为空
```

要求：

```text
不要抛出未处理异常
给出保守默认值
日志记录原因
核心流程继续执行
```

---

## 22. 初始版本明确不做的事情

为了保持轻量，第一版不要做：

```text
复杂知识图谱数据库
复杂聚类算法
复杂机器学习排序模型
多用户权限
团队协作空间
在线部署
分布式抓取
跨语言语义聚类
自动生成 PPT
复杂图表仪表盘
邮件 / IM 推送
完整 RAG 问答系统
自动事实核查
```

这些可以留到后续版本。

---

## 23. 验收标准

完成后系统应满足：

1. 可以从本地 JSON 或 mock 文章数据跑完整 pipeline。
2. 可以创建 SQLite 数据库和所有表。
3. 可以保存文章、事件、来源、评分、反馈、报告和预警。
4. 可以将重复文章合并。
5. 可以将相似文章聚成事件。
6. 每个事件有证据链。
7. 每个事件有四维评分和总等级。
8. 可以生成 Markdown 报告。
9. 可以做本周 vs 上周、本月 vs 上月的趋势对比。
10. 可以用主题知识图谱进行基本分类。
11. 可以记录来源健康状态。
12. 可以保存用户反馈。
13. 可以搜索历史事件和报告。
14. 可以基于事件生成深挖 Markdown。
15. 可以生成本地预警。
16. 所有核心逻辑有单元测试。
17. 不依赖真实 LLM 也能跑通。
18. 所有 magic number 尽量放入 config。
19. 代码结构清晰，方便接入现有前端 UI。
20. 初始版本保持简单，不要过度工程化。

---

## 24. 给 Codex 的执行顺序

请按以下顺序实现，不要一次性实现所有复杂功能。

---

### Step 1：数据库与模型

实现：

```text
models/
db/
migrations.py
database.py
```

目标：

```text
SQLite 自动创建
所有表创建成功
基础 CRUD 可用
```

---

### Step 2：文章入库与去重

实现：

```text
url_normalizer.py
deduplicator.py
```

目标：

```text
URL/hash 去重可用
近似重复接口可用
```

embedding 可先 mock。

---

### Step 3：事件聚类

实现：

```text
event_clusterer.py
```

目标：

```text
文章可以归入事件
没有匹配则创建新事件
事件中心向量可以更新
```

---

### Step 4：主题分类

实现：

```text
topic_graph.py
topic_classifier.py
```

目标：

```text
可以将文章和事件归入 AI Coding / AI Testing / AI DevOps 等主题
```

---

### Step 5：证据链

实现：

```text
evidence_builder.py
citation_builder.py
```

目标：

```text
每个事件能输出主来源和相关来源
```

---

### Step 6：评分系统

实现：

```text
signal_extractor.py
scorer.py
```

目标：

```text
每个事件输出四维评分、总分、等级和评分明细
```

---

### Step 7：趋势对比

实现：

```text
trend_analyzer.py
```

目标：

```text
支持本周 vs 上周、本月 vs 上月
```

---

### Step 8：来源质量与健康

实现：

```text
source_quality.py
source_health.py
```

目标：

```text
记录抓取成功/失败
更新 health_status
```

---

### Step 9：用户反馈

实现：

```text
feedback_service.py
```

目标：

```text
保存 useful/noise/track/ignore/deep_dive
```

---

### Step 10：报告、检索、深挖、预警

实现：

```text
report_generator.py
knowledge_search.py
deep_dive_service.py
alert_engine.py
```

目标：

```text
生成 Markdown 报告
搜索历史事件和报告
生成事件深挖
生成本地预警
```

---

## 25. 示例 mock 输入

用于测试 pipeline：

```json
[
  {
    "id": "article_001",
    "title": "GitHub Copilot adds coding agent capabilities",
    "url": "https://github.blog/example/copilot-coding-agent",
    "source_name": "GitHub Blog",
    "source_type": "official_blog",
    "published_at": "2026-06-12T10:00:00",
    "summary": "GitHub Copilot can now work on issues, modify code, run tests and create pull requests.",
    "content": "GitHub Copilot introduces coding agent capabilities for issue handling, code changes, tests and pull requests.",
    "entities": ["GitHub", "Copilot", "Coding Agent"],
    "keywords": ["coding agent", "issue", "pull request", "test"]
  },
  {
    "id": "article_002",
    "title": "Developers test GitHub Copilot coding agent on real issues",
    "url": "https://developer.example.com/copilot-agent-test",
    "source_name": "Developer Blog",
    "source_type": "developer_blog",
    "published_at": "2026-06-13T12:00:00",
    "summary": "A developer tested Copilot coding agent on repository issues and evaluated its pull requests.",
    "content": "The developer tested the new coding agent on real issues and reviewed generated pull requests and tests.",
    "entities": ["GitHub", "Copilot"],
    "keywords": ["coding agent", "pull request", "test", "repository"]
  },
  {
    "id": "article_003",
    "title": "New AI testing tool generates unit tests from requirements",
    "url": "https://example.com/ai-testing-requirements",
    "source_name": "Tech Media",
    "source_type": "tech_media",
    "published_at": "2026-06-14T09:00:00",
    "summary": "A new AI testing tool generates unit tests from requirement descriptions.",
    "content": "The tool connects requirement engineering with unit test generation for software teams.",
    "entities": ["AI Testing"],
    "keywords": ["test generation", "unit test", "requirements"]
  }
]
```

---

## 26. 预期输出示例

事件卡片：

```json
{
  "id": "event_001",
  "title": "GitHub Copilot 引入 Coding Agent 能力",
  "topic": "Coding Agent",
  "subtopic": "Agentic Software Engineering",
  "article_count": 2,
  "source_count": 2,
  "grade": "S",
  "total_score": 88,
  "evidence": {
    "primary_source": "GitHub Blog",
    "supporting_sources": ["Developer Blog"]
  },
  "insight": "GitHub Copilot 正在从代码补全工具向任务级研发代理演进，开始覆盖 issue 理解、代码修改、测试和 PR 流程。"
}
```

---

## 27. 最终提醒

这是一个本地轻量系统，不是企业级情报平台。

请优先保证：

```text
能跑通
可解释
可测试
易修改
不复杂
```

不要追求：

```text
架构华丽
算法复杂
模块过多
过早抽象
```

系统第一版的成功标准只有一个：

```text
把分散的 AI for 软件工程信息，稳定整理成少量高质量事件洞察。
```
