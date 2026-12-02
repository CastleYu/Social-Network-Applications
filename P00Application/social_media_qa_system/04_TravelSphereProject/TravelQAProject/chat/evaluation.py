import hashlib
import json
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from time import perf_counter

from django.conf import settings

from .constants import (
    ApiKey,
    EvaluationAsset,
    EvaluationDefault,
    EvaluationState,
    ModelLabel,
    ModelType,
)
from .errors import ApiError
from .models import EvaluationQuestionAnswer
from .retriever import RetrieverRegistry
from .utils.ds_utils import remove_emojis


class TextNormalizer:
    @staticmethod
    def run(text):
        return " ".join(remove_emojis(text).split())


class SampleSelector:
    def take(self, size):
        records = list(EvaluationQuestionAnswer.objects.filter(label=1).iterator())
        records.sort(key=self._key)
        return records[: min(size, len(records))]

    @staticmethod
    def _key(record):
        value = f"{record.question}\0{record.answer}".encode("utf-8")
        return hashlib.sha256(value).digest()


class MetricAccumulator:
    def __init__(self, name, size):
        self.name = name
        self.size = size
        self.hits_1 = 0
        self.hits_3 = 0
        self.reciprocal = 0.0
        self.precision = 0.0
        self.recall = 0.0
        self.f1 = 0.0
        self.covered = 0
        self.latencies = []

    def add(self, expected, answers, elapsed):
        self.latencies.append(elapsed * 1000)
        if answers:
            self.covered += 1
        normalized = [TextNormalizer.run(item) for item in answers]
        target = TextNormalizer.run(expected)
        if target not in normalized:
            return
        rank = normalized.index(target) + 1
        self.hits_3 += 1
        self.reciprocal += 1 / rank
        self.precision += 1 / 3
        self.recall += 1
        self.f1 += 0.5
        if rank == 1:
            self.hits_1 += 1

    def payload(self):
        if not self.size:
            return self.unavailable("评估样本为空")
        ordered = sorted(self.latencies)
        p95 = ordered[max(0, ceil(len(ordered) * 0.95) - 1)] if ordered else 0.0
        return {
            ApiKey.NAME: self.name,
            ApiKey.STATUS: EvaluationState.READY,
            ApiKey.SAMPLE_SIZE: self.size,
            ApiKey.HIT_AT_1: round(self.hits_1 / self.size, 4),
            ApiKey.HIT_AT_3: round(self.hits_3 / self.size, 4),
            ApiKey.MRR_AT_3: round(self.reciprocal / self.size, 4),
            ApiKey.PRECISION_AT_3: round(self.precision / self.size, 4),
            ApiKey.RECALL_AT_3: round(self.recall / self.size, 4),
            ApiKey.F1_AT_3: round(self.f1 / self.size, 4),
            ApiKey.COVERAGE: round(self.covered / self.size, 4),
            ApiKey.MEAN_LATENCY_MS: round(sum(ordered) / len(ordered), 2) if ordered else 0.0,
            ApiKey.P95_LATENCY_MS: round(p95, 2),
            ApiKey.ERROR: "",
        }

    def unavailable(self, message):
        return {
            ApiKey.NAME: self.name,
            ApiKey.STATUS: EvaluationState.UNAVAILABLE,
            ApiKey.SAMPLE_SIZE: self.size,
            ApiKey.HIT_AT_1: None,
            ApiKey.HIT_AT_3: None,
            ApiKey.MRR_AT_3: None,
            ApiKey.PRECISION_AT_3: None,
            ApiKey.RECALL_AT_3: None,
            ApiKey.F1_AT_3: None,
            ApiKey.COVERAGE: None,
            ApiKey.MEAN_LATENCY_MS: None,
            ApiKey.P95_LATENCY_MS: None,
            ApiKey.ERROR: message,
        }


class QaEvaluator:
    labels = {
        ModelType.RETRIEVAL: ModelLabel.RETRIEVAL,
        ModelType.MACHINE_LEARNING: ModelLabel.MACHINE_LEARNING,
        ModelType.FINE_TUNING: ModelLabel.FINE_TUNING,
    }

    def __init__(self, registry=None, selector=None):
        self.registry = registry or RetrieverRegistry()
        self.selector = selector or SampleSelector()

    def run(self, models=None, size=EvaluationDefault.SIZE):
        selected = tuple(models or ModelType)
        records = self.selector.take(size)
        rows = [self._one(model, records) for model in selected]
        positive = EvaluationQuestionAnswer.objects.filter(label=1).count()
        negative = EvaluationQuestionAnswer.objects.filter(label=0).count()
        return {
            ApiKey.GENERATED_AT: datetime.now(UTC).isoformat(),
            ApiKey.MODELS: rows,
            ApiKey.DATASET: {
                ApiKey.SAMPLE_SIZE: len(records),
                ApiKey.POSITIVE_COUNT: positive,
                ApiKey.NEGATIVE_COUNT: negative,
                ApiKey.METRIC_NOTE: "评估集仅含正样本，使用答案命中排序指标，不报告二分类准确率。",
            },
            ApiKey.DESCRIPTION: "指标由 evaluate_qa 管理命令在真实数据库和本地模型上离线复算。",
        }

    def _one(self, model, records):
        metric = MetricAccumulator(self.labels[model], len(records))
        try:
            retriever = self.registry.get(model)
            for record in records:
                started = perf_counter()
                answers = retriever.search(record.question)
                metric.add(record.answer, answers, perf_counter() - started)
            return metric.payload()
        except ApiError as exc:
            return metric.unavailable(exc.message)


class EvaluationStore:
    def __init__(self):
        self.repo = Path(settings.BASE_DIR).parents[1]
        self.latest = self.repo / "artifacts" / EvaluationAsset.DIR / EvaluationAsset.LATEST
        self.baseline = Path(__file__).parent / EvaluationAsset.DATA_DIR / EvaluationAsset.BASELINE

    def load(self):
        for path in (self.latest, self.baseline):
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))
        return {
            ApiKey.GENERATED_AT: "",
            ApiKey.MODELS: [],
            ApiKey.DATASET: {},
            ApiKey.DESCRIPTION: "尚未生成评估结果，请运行 evaluate_qa。",
        }

    def save(self, payload, target=None):
        path = self._path(target) if target else self.latest
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def _path(self, target):
        path = Path(target)
        return path if path.is_absolute() else Path(settings.BASE_DIR) / path
