# 分析与知识图谱流水线

本流水线以当前 SQLite 中的真实旅游问答和景点表为输入，形成可复算的领域实体关系、文本聚类散点图，以及每个聚类对应的词云。它取代了旧脚本中的硬编码路径、明文 Neo4j 凭据和不可复现的人工指标。

```powershell
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py run_analysis_pipeline
```

默认读取前 3000 条问答、固定随机种子并输出到 `artifacts/analysis`。可用 `--limit`、`--clusters` 与 `--output` 调整；默认不会修改数据库或连接外部图数据库。

## 图谱边界

- 景点实体来自 `chat_spots`，剔除空值、单字符值和历史脏表头 `title`。
- 领域属性由集中常量中的关键词规则识别，关系为 `HAS_ASPECT`，边权是问答中的共同出现次数。
- `knowledge-graph.json` 是无需外部服务即可审计和演示的正式产物。
- 仅显式传入 `--neo4j` 时才连接 Neo4j；连接参数来自 `NEO4J_URI`、`NEO4J_USER`、`NEO4J_PASSWORD`。`--clear-neo4j` 会清理本项目标签下的图节点，应谨慎使用。

## 聚类边界

聚类复用数据库中已完成停用词处理的 `cuts` 分词结果，通过词级 TF-IDF、MiniBatchKMeans 和固定随机种子计算；二维图使用 TruncatedSVD，仅用于展示。`analysis-summary.json` 持久化每簇规模、中心高权重词、惯性和轮廓系数。所有指标均由当前输入重新计算，不再使用静态假数据。
