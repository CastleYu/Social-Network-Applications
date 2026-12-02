# 项目闭环运行手册

正式 Web 应用入口位于 `04_TravelSphereProject/TravelQAProject`。先创建虚拟环境并安装运行、模型和数据三组依赖；从 `P00Application/social_media_qa_system` 执行。直接执行 `manage.py` 时，从当前进程环境读取配置，变量名见 `.env.example`。容器启动见[部署说明](deployment.md)。完整评估使用本地数据库、数据分片和模型，数据位置见[数据流水线](data-pipeline.md)。

## 一键复算

```powershell
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py run_project_pipeline
```

默认流程依次完成：百万级数据资产审计、倒排索引只读计划、领域图谱、3000 条问答聚类及词云、三种问答模型的 30 条固定样本评估、三种输入模式的共享链路评估。结果写入 `04_TravelSphereProject/TravelQAProject/artifacts/project-run`，该运行目录不进入 Git。

- `--quick` 只评估字符检索，用于快速冒烟；完整验收不要使用。
- `--apply-index` 会在事务中重建派生倒排索引；默认只生成计划，不修改业务数据库。
- `--size`、`--limit`、`--clusters` 控制评估样本和分析规模。
- `--output` 可指定另一运行目录。

爬虫和 SparkAI 问答生成依赖外部站点、浏览器与私有凭据，不在部署启动或一键复算中自动执行。当前资产由数据清单记录来源文件数、哈希与行数；如需重新采集或生成，应在隔离的数据构建环境执行，并在导入前重新审计清单。

## Web 验收

```powershell
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py migrate --check
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py check
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py runserver 127.0.0.1:8000
```

检查 `/api/health/`、首页三种模型问答、图片失败反馈和 `/analysis/`。生产环境必须使用 WSGI 服务，不应使用 Django 开发服务器。
