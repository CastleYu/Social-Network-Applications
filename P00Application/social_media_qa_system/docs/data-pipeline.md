# 数据流水线

## 正式入口

从 `P00Application/social_media_qa_system` 执行。将爬虫输出保留在 `01_DataCrawler/携程爬取/data/`，备份放在 `01_DataCrawler/携程爬取/备份/data/`，评论分片放在 `04_TravelSphereProject/data_generator/qa_pair_gen/data/`。问答数据库可通过 `DJANGO_DB_PATH` 指定本机路径。

```powershell
.venv\Scripts\python.exe -B 04_TravelSphereProject\TravelQAProject\manage.py run_data_pipeline
```

默认流程是只读的：验证爬虫资产、17 个正式评论分片、数据库记录数，并计算倒排索引重建计划。清单写入 `artifacts/manifests/data-latest.json`。

需要原子替换数据库中的倒排索引时显式执行：

```powershell
.venv\Scripts\python.exe -B 04_TravelSphereProject\TravelQAProject\manage.py run_data_pipeline --apply-index
```

`--apply-index` 会在数据库事务中先删除旧索引再批量写入新索引，写入的是 Django 实际一基主键。未传该参数时绝不修改数据库。

## 本地清单

审计会记录目录内文件的相对路径、哈希、行数和数据库计数。归档清单时使用本机路径。

## 数据生成边界

评论分片是不可变输入，问答表是模型生成后的派生数据，倒排索引是可重建派生数据。外部 Spark API 凭据不写入源码；未配置凭据时只允许使用既有问答数据和只读审计，不在流水线中隐式向外部服务发送评论。
