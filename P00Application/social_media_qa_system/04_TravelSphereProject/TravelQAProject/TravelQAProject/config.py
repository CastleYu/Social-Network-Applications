import os
from enum import StrEnum
from pathlib import Path


class EnvKey(StrEnum):
    SECRET = "DJANGO_SECRET_KEY"
    DEBUG = "DJANGO_DEBUG"
    HOSTS = "DJANGO_ALLOWED_HOSTS"
    ORIGINS = "DJANGO_CSRF_TRUSTED_ORIGINS"
    DB = "DJANGO_DB_PATH"
    SSL_REDIRECT = "DJANGO_SECURE_SSL_REDIRECT"
    SESSION_SECURE = "DJANGO_SESSION_COOKIE_SECURE"
    CSRF_SECURE = "DJANGO_CSRF_COOKIE_SECURE"
    HSTS = "DJANGO_HSTS_SECONDS"


class AppDefault(StrEnum):
    SECRET = "django-insecure-local-development-only-change-before-deploy"
    HOSTS = "127.0.0.1,localhost"
    LANG = "zh-hans"
    ZONE = "Asia/Shanghai"


class AppConfig:
    _TRUE = frozenset({"1", "true", "yes", "on"})

    @classmethod
    def text(cls, key, default=""):
        return os.getenv(key, default).strip()

    @classmethod
    def flag(cls, key, default=False):
        raw = cls.text(key)
        return default if not raw else raw.lower() in cls._TRUE

    @classmethod
    def items(cls, key, default=""):
        return [item.strip() for item in cls.text(key, default).split(",") if item.strip()]

    @classmethod
    def path(cls, key, default):
        raw = cls.text(key)
        return Path(raw).expanduser() if raw else Path(default)

    @classmethod
    def number(cls, key, default=0):
        raw = cls.text(key)
        return int(raw) if raw else int(default)
