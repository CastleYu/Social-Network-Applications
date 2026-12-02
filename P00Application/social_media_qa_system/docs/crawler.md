# 携程评论采集入口

旧爬虫依赖个人电脑上的 chromedriver 绝对路径、全局行号和一次性脚本工作目录。正式入口复用原 `景点网址.txt`，每行格式仍为 `URL 景点名`：

```powershell
.venv\Scripts\python.exe 04_TravelSphereProject\TravelQAProject\manage.py crawl_ctrip --max-pages 1
```

默认使用 Selenium Manager 发现系统 Chrome 与匹配驱动，无需硬编码路径；必要时可传 `--driver-path`。默认无头运行，`--headful` 用于诊断。已有 `result_景点名.xls` 会跳过，因此可按景点恢复；只有显式 `--overwrite` 才替换已有文件。完成后输出 `crawl-summary.json`，记录每个景点的 URL、文件、行数、跳过和失败原因。

`--source` 和 `--output` 可切换到隔离目录，`--max-pages` 用于小规模验收。采集受目标站点 DOM、访问频率与服务条款影响，可在本机审计已采集的数据；命令可复现不等同于保证目标站点始终允许采集。
