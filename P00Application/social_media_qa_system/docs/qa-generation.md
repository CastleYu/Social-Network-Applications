# 模型问答生成与导入

正式生成入口读取已审计的 `comments_*.xlsx`，按景点与 3200 字符边界分批，调用 SparkAI 后把结构化问答追加到 JSONL。批次 ID 由来源、景点与评论内容哈希得到，重复运行会跳过已完成批次。

只验证分批、不发送评论：

```powershell
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py generate_qa_pairs --dry-run --max-batches 1
```

真实生成需要配置 `.env.example` 中的 `SPARKAI_*`，并意味着把评论批次发送到讯飞服务。执行前必须确认数据发送授权、服务条款和成本；仓库不保存密钥。

生成后先做只读导入计划，再显式写入：

```powershell
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py import_qa_pairs artifacts\generated-qa\qa-pairs.jsonl
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py import_qa_pairs artifacts\generated-qa\qa-pairs.jsonl --apply
```

导入会校验非空问答、去重、复用项目分词与停用词规则，并在事务中批量写入。写入后运行 `rebuild_qa_index --apply` 或完整项目流水线的 `--apply-index` 重建派生索引。
