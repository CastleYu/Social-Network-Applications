import json
from datetime import UTC, datetime

from .constants import ModelAsset, ModelKind
from .model_store import SentenceModelStore
from .models import QuestionAnswer


class FineTuneService:
    def __init__(self, store=None):
        self.store = store or SentenceModelStore()

    def run(self, size=1000, epochs=1, batch=8):
        from sentence_transformers import InputExample, losses
        from torch.utils.data import DataLoader

        records = list(
            QuestionAnswer.objects.exclude(question="").exclude(answer="").order_by("id")[:size]
        )
        if len(records) < 2:
            raise ValueError("训练数据至少需要 2 条问答记录")
        model = self.store.load(ModelKind.BASE)
        samples = [InputExample(texts=[item.question, item.answer]) for item in records]
        loader = DataLoader(samples, shuffle=True, batch_size=batch)
        loss = losses.MultipleNegativesRankingLoss(model)
        target = self.store.path(ModelKind.FINE_TUNED)
        target.parent.mkdir(parents=True, exist_ok=True)
        model.fit(
            train_objectives=[(loader, loss)],
            epochs=epochs,
            warmup_steps=max(1, len(loader) // 10),
            output_path=str(target),
            show_progress_bar=True,
        )
        meta = {
            "trained_at": datetime.now(UTC).isoformat(),
            "source": "chat_questionanswer",
            "sample_size": len(records),
            "epochs": epochs,
            "batch_size": batch,
            "base_model": ModelAsset.BASE_ID,
        }
        (target / ModelAsset.META_FILE).write_text(
            json.dumps(meta, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        SentenceModelStore.clear()
        return target, meta
