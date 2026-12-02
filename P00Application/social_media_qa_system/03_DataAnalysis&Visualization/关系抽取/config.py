import os
from dataclasses import dataclass
from enum import StrEnum


class GraphEnv(StrEnum):
    URI = "NEO4J_URI"
    USER = "NEO4J_USER"
    PASSWORD = "NEO4J_PASSWORD"


class GraphDefault(StrEnum):
    URI = "neo4j://localhost:7687"
    USER = "neo4j"


@dataclass(frozen=True)
class GraphConfig:
    uri: str
    user: str
    password: str

    @classmethod
    def load(cls):
        return cls(
            uri=os.getenv(GraphEnv.URI, GraphDefault.URI).strip(),
            user=os.getenv(GraphEnv.USER, GraphDefault.USER).strip(),
            password=os.getenv(GraphEnv.PASSWORD, "").strip(),
        )

    def require(self):
        if not self.password:
            raise RuntimeError("Neo4j is not configured: password")
