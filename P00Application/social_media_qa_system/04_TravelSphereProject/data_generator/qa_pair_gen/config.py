import os
from dataclasses import dataclass
from enum import StrEnum


class SparkEnv(StrEnum):
    URL = "SPARKAI_URL"
    APP_ID = "SPARKAI_APP_ID"
    SECRET = "SPARKAI_API_SECRET"
    KEY = "SPARKAI_API_KEY"
    DOMAIN = "SPARKAI_DOMAIN"


class SparkDefault(StrEnum):
    URL = "wss://spark-api.xf-yun.com/v3.5/chat"
    DOMAIN = "generalv3.5"


@dataclass(frozen=True)
class SparkConfig:
    url: str
    app_id: str
    secret: str
    key: str
    domain: str

    @classmethod
    def load(cls):
        return cls(
            url=os.getenv(SparkEnv.URL, SparkDefault.URL).strip(),
            app_id=os.getenv(SparkEnv.APP_ID, "").strip(),
            secret=os.getenv(SparkEnv.SECRET, "").strip(),
            key=os.getenv(SparkEnv.KEY, "").strip(),
            domain=os.getenv(SparkEnv.DOMAIN, SparkDefault.DOMAIN).strip(),
        )

    def require(self):
        missing = [name for name, value in (("app_id", self.app_id), ("secret", self.secret), ("key", self.key)) if not value]
        if missing:
            raise RuntimeError(f"SparkAI is not configured: {', '.join(missing)}")
