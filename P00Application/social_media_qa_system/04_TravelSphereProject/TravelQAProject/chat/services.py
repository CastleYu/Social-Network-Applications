from .constants import ErrorCode, InputType
from .contracts import QueryResult
from .errors import DependencyUnavailable
from .retriever import RetrieverRegistry
from .utils.image_process import OcrClient, OcrError


class QueryService:
    def __init__(self, registry=None, ocr=None):
        self.registry = registry or RetrieverRegistry()
        self.ocr = ocr or OcrClient()

    def ask(self, request):
        query = self._query(request)
        retriever = self.registry.get(request.model)
        answers = retriever.search(query)
        return QueryResult(request=request, query=query, answers=answers)

    def _query(self, request):
        if request.input_type is not InputType.IMAGE:
            return request.data
        try:
            return self.ocr.read(request.data)
        except OcrError as exc:
            raise DependencyUnavailable(ErrorCode.OCR_UNAVAILABLE, str(exc)) from exc
