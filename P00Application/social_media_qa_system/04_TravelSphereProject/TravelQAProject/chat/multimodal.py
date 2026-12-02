import json
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from django.conf import settings

from .constants import (
    ApiKey,
    EvaluationAsset,
    EvaluationDefault,
    ImageValue,
    InputType,
    ModelLabel,
    ModelType,
    MultimodalBoundary,
    MultimodalKey,
    MultimodalLabel,
    MultimodalNote,
)
from .contracts import QueryRequest
from .evaluation import MetricAccumulator, SampleSelector
from .retriever import RetrieverRegistry
from .services import QueryService


class FixtureOcr:
    def __init__(self, text):
        self.text = text

    def read(self, image):
        return self.text


class MultimodalEvaluator:
    labels = {
        InputType.TEXT: MultimodalLabel.TEXT,
        InputType.SPEECH: MultimodalLabel.SPEECH,
        InputType.IMAGE: MultimodalLabel.IMAGE,
    }
    boundaries = {
        InputType.TEXT: MultimodalBoundary.TEXT,
        InputType.SPEECH: MultimodalBoundary.SPEECH,
        InputType.IMAGE: MultimodalBoundary.IMAGE,
    }
    notes = {
        InputType.TEXT: MultimodalNote.TEXT,
        InputType.SPEECH: MultimodalNote.SPEECH,
        InputType.IMAGE: MultimodalNote.IMAGE,
    }

    def __init__(self, registry=None, selector=None):
        self.registry = registry or RetrieverRegistry()
        self.selector = selector or SampleSelector()

    def run(self, size=EvaluationDefault.SIZE):
        records = self.selector.take(size)
        modes = [self._one(mode, records) for mode in InputType]
        return {
            ApiKey.GENERATED_AT: datetime.now(UTC).isoformat(),
            MultimodalKey.MODEL: ModelLabel.RETRIEVAL,
            MultimodalKey.MODES: modes,
            ApiKey.DESCRIPTION: "三种输入统一进入问答服务；外部识别能力按边界单独披露。",
        }

    def _one(self, mode, records):
        metric = MetricAccumulator(self.labels[mode], len(records))
        for record in records:
            request = QueryRequest(
                input_type=mode,
                model=ModelType.RETRIEVAL,
                data=ImageValue.FIXTURE if mode is InputType.IMAGE else record.question,
            )
            ocr = FixtureOcr(record.question) if mode is InputType.IMAGE else None
            service = QueryService(registry=self.registry, ocr=ocr)
            started = perf_counter()
            result = service.ask(request)
            metric.add(record.answer, result.answers, perf_counter() - started)
        payload = metric.payload()
        payload[ApiKey.INPUT_TYPE] = mode
        payload[MultimodalKey.BOUNDARY] = self.boundaries[mode]
        payload[MultimodalKey.NOTE] = self.notes[mode]
        return payload


class MultimodalStore:
    def __init__(self):
        self.repo = Path(settings.BASE_DIR).parents[1]
        self.latest = self.repo / "artifacts" / EvaluationAsset.DIR / EvaluationAsset.MULTIMODAL_LATEST
        self.baseline = Path(__file__).parent / EvaluationAsset.DATA_DIR / EvaluationAsset.MULTIMODAL_BASELINE

    def load(self):
        for path in (self.latest, self.baseline):
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
        return {
            ApiKey.GENERATED_AT: "",
            MultimodalKey.MODES: [],
            ApiKey.DESCRIPTION: "尚未生成多模态评估结果，请运行 evaluate_multimodal。",
        }

    def save(self, payload, target=None):
        path = self._path(target) if target else self.latest
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    @staticmethod
    def _path(target):
        path = Path(target)
        return path if path.is_absolute() else Path(settings.BASE_DIR) / path
