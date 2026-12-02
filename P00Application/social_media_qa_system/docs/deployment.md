# 部署说明

## 容器运行

复制 `.env.example` 为 `.env`，至少替换 `DJANGO_SECRET_KEY`。本地 HTTP 演示可保持四个安全开关的默认值；接入 HTTPS 反向代理后，应启用 SSL 重定向、安全 Cookie，并将 HSTS 设置为经过验证的有效期。

```powershell
docker compose up --build
```

容器使用 Gunicorn 和 WhiteNoise，在启动时迁移数据库。Compose 把宿主机的 `./local-data` 挂载到容器的 `/var/lib/travel-qa`。首次运行会创建空库。需要使用已有数据时，将 SQLite 备份放到这个目录并命名为 `db.sqlite3`，或通过 `QA_DATA_DIR` 选择其他本地目录。此 SQLite 部署适用于单实例。

## 安全边界

- 仓库和镜像不保存 OCR、SparkAI、Hugging Face 或 Neo4j 私钥。
- `DJANGO_ALLOWED_HOSTS` 与 `DJANGO_CSRF_TRUSTED_ORIGINS` 必须按域名收紧。
- 外部 HTTPS 终止后启用 `DJANGO_SECURE_SSL_REDIRECT`、两个安全 Cookie 和 HSTS；首次上线不要直接使用 HSTS preload。
- `/api/health/` 仅返回服务、数据库和问答数量，不暴露配置或凭据。

CI 在 Python 3.12 上运行 Django 测试、`check --deploy` 和静态文件收集。课程数据与本地模型较大，不在 CI 中重新训练或重新爬取；这些产物通过独立清单和离线命令验收。
