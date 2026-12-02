# Social Network Applications

旅游问答系统位于 [P00Application/social_media_qa_system](P00Application/social_media_qa_system)。进入该目录后安装 `requirements/runtime.txt`，创建本地配置并运行 Django 迁移。命令和数据依赖见[运行手册](P00Application/social_media_qa_system/docs/project-runbook.md)，容器和 SQLite 挂载见[部署说明](P00Application/social_media_qa_system/docs/deployment.md)。

课程数据、数据库、模型权重和服务凭据由运行者保存在本机。P03 的预处理笔记本需要将原始表格放回 `P03preprocess/original_data/`。P04 的推荐应用通过 `P04_DJANGO_DB_PATH` 读取本机 SQLite，默认在 `P04Search/db.sqlite3`，启动时使用 `P04_DJANGO_SECRET_KEY`。本机调试可设置 `P04_DJANGO_DEBUG=true`。P02 的登录 Cookie 由现有流程保存在本机。
