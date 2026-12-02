from abc import ABC, abstractmethod

from .constants import ModelKind, ModelType, QueryLimit
from .model_store import SentenceModelStore
from .repositories import QuestionRepository
from .utils.ds_utils import remove_emojis
from .utils.string_matcher import sim_by_levenshtein


class BaseRetriever(ABC):
    def __init__(self, repo=None):
        self.repo = repo or QuestionRepository()

    @abstractmethod
    def search(self, query, top_k=QueryLimit.ANSWERS):
        raise NotImplementedError

    @staticmethod
    def unique(scored, top_k):
        answers = []
        seen = set()
        for _, record in scored:
            answer = remove_emojis(record.answer).strip()
            if not answer or answer in seen:
                continue
            seen.add(answer)
            answers.append(answer)
            if len(answers) >= int(top_k):
                break
        return tuple(answers)


class TextRetriever(BaseRetriever):
    def search(self, query, top_k=QueryLimit.ANSWERS):
        records = self.repo.candidates(query, QueryLimit.TEXT_CANDIDATES)
        scored = [(sim_by_levenshtein(query, record.question), record) for record in records]
        scored.sort(key=lambda item: item[0], reverse=True)
        return self.unique(scored, top_k)


class SemanticRetriever(BaseRetriever):
    def __init__(self, repo=None, store=None, kind=ModelKind.BASE):
        super().__init__(repo)
        self.store = store or SentenceModelStore()
        self.kind = kind

    def search(self, query, top_k=QueryLimit.ANSWERS):
        records = self.repo.candidates(query, QueryLimit.SEMANTIC_CANDIDATES)
        if not records:
            return tuple()
        model = self.store.load(self.kind)
        texts = [query, *(record.question for record in records)]
        vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        scores = vectors[1:] @ vectors[0]
        scored = list(zip(scores.tolist(), records))
        scored.sort(key=lambda item: item[0], reverse=True)
        return self.unique(scored, top_k)

class FineTunedRetriever(SemanticRetriever):
    def __init__(self, repo=None, store=None):
        super().__init__(repo=repo, store=store, kind=ModelKind.FINE_TUNED)


class RetrieverRegistry:
    def __init__(self):
        self._items = {
            ModelType.RETRIEVAL: TextRetriever(),
            ModelType.MACHINE_LEARNING: SemanticRetriever(),
            ModelType.FINE_TUNING: FineTunedRetriever(),
        }

    def get(self, model):
        return self._items[model]
