import os
from pathlib import Path
from threading import Lock

from django.conf import settings

from .constants import ErrorCode, ModelAsset, ModelEnv, ModelKind
from .errors import DependencyUnavailable


class SentenceModelStore:
    _items = {}
    _lock = Lock()

    def __init__(self, root=None):
        self.repo = Path(settings.BASE_DIR).parents[1]
        self.root = Path(root) if root else self.repo / ModelAsset.CACHE_DIR

    def path(self, kind):
        env = ModelEnv.BASE_PATH if kind is ModelKind.BASE else ModelEnv.FINE_TUNED_PATH
        default = ModelAsset.BASE_DIR if kind is ModelKind.BASE else ModelAsset.FINE_TUNED_DIR
        raw = Path(os.getenv(env, str(Path(ModelAsset.CACHE_DIR) / default)))
        return raw if raw.is_absolute() else self.repo / raw

    def ready(self, kind):
        path = self.path(kind)
        return path.is_dir() and (
            any(path.rglob(ModelAsset.WEIGHT_GLOB))
            or any(path.rglob(ModelAsset.LEGACY_WEIGHT))
        )

    def load(self, kind):
        path = self.path(kind).resolve()
        key = str(path)
        if key in self._items:
            return self._items[key]
        if not self.ready(kind):
            label = "基础" if kind is ModelKind.BASE else "微调"
            raise DependencyUnavailable(ErrorCode.MODEL_UNAVAILABLE, f"{label}模型尚未准备")
        with self._lock:
            if key in self._items:
                return self._items[key]
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise DependencyUnavailable(ErrorCode.MODEL_UNAVAILABLE, "机器学习模型依赖未安装") from exc
            try:
                self._items[key] = SentenceTransformer(str(path))
            except (OSError, ValueError) as exc:
                raise DependencyUnavailable(ErrorCode.MODEL_UNAVAILABLE, "机器学习模型加载失败") from exc
            return self._items[key]

    @classmethod
    def clear(cls):
        with cls._lock:
            cls._items.clear()


class ModelPreparer:
    def __init__(self, store=None):
        self.store = store or SentenceModelStore()

    def run(self, force=False):
        target = self.store.path(ModelKind.BASE)
        if self.store.ready(ModelKind.BASE) and not force:
            return target
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise DependencyUnavailable(ErrorCode.MODEL_UNAVAILABLE, "机器学习模型依赖未安装") from exc
        target.parent.mkdir(parents=True, exist_ok=True)
        model = SentenceTransformer(
            ModelAsset.BASE_ID,
            cache_folder=str(self.store.root / ModelAsset.HF_CACHE_DIR),
            token=os.getenv(ModelEnv.HF_TOKEN) or None,
        )
        model.save(str(target))
        SentenceModelStore.clear()
        return target
