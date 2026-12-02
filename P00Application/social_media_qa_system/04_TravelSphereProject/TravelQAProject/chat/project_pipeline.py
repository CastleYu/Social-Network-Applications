import json
from datetime import UTC, datetime
from pathlib import Path

from django.conf import settings

from .analysis_pipeline import AnalysisPipeline
from .constants import (
    AnalysisRule,
    ApiKey,
    EvaluationDefault,
    ManifestKey,
    ModelType,
    ProjectKey,
    ProjectPath,
)
from .data_pipeline import DataManifestStore, DataPipeline
from .evaluation import EvaluationStore, QaEvaluator
from .multimodal import MultimodalEvaluator, MultimodalStore


class ProjectPaths:
    def __init__(self, root=None):
        value = Path(root) if root else Path(ProjectPath.ROOT)
        self.root = value if value.is_absolute() else Path(settings.BASE_DIR) / value

    def make(self):
        self.root.mkdir(parents=True, exist_ok=True)
        return self.root

    def file(self, name):
        return self.make() / name


class ProjectPipeline:
    def __init__(self, root=None):
        self.paths = ProjectPaths(root)

    def run(
        self,
        size=EvaluationDefault.SIZE,
        limit=AnalysisRule.LIMIT,
        clusters=AnalysisRule.CLUSTERS,
        apply_index=False,
        quick=False,
    ):
        root = self.paths.make()
        data = DataPipeline().run(apply_index=apply_index)
        DataManifestStore().save(data[ManifestKey.MANIFEST], root / ProjectPath.DATA)
        _, analysis = AnalysisPipeline(root / ProjectPath.ANALYSIS).run(limit, clusters)
        models = [ModelType.RETRIEVAL] if quick else list(ModelType)
        evaluation = QaEvaluator().run(models=models, size=size)
        EvaluationStore().save(evaluation, root / ProjectPath.EVALUATION)
        multimodal = MultimodalEvaluator().run(size=size)
        MultimodalStore().save(multimodal, root / ProjectPath.MULTIMODAL)
        payload = {
            ApiKey.GENERATED_AT: datetime.now(UTC).isoformat(),
            ProjectKey.OUTPUT_ROOT: str(root),
            ProjectKey.QUICK: quick,
            ProjectKey.DATA: data,
            ProjectKey.ANALYSIS: analysis,
            ProjectKey.EVALUATION: evaluation,
            ProjectKey.MULTIMODAL: multimodal,
        }
        self.paths.file(ProjectPath.SUMMARY).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return payload
