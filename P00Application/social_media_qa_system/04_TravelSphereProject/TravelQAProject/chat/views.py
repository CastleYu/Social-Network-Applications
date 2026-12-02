import logging

from django.http import JsonResponse
from django.views import View
from django.views.generic import TemplateView

from .constants import ApiKey, ApiStatus, HttpMethod, TemplateName
from .contracts import QueryRequest
from .errors import ApiError, InternalError
from .evaluation import EvaluationStore
from .multimodal import MultimodalStore
from .services import QueryService


class ChatView(TemplateView):
    template_name = TemplateName.CHAT


class QueryView(View):
    http_method_names = [HttpMethod.POST, HttpMethod.OPTIONS]
    logger = logging.getLogger(__name__)
    service = QueryService()

    def post(self, request):
        try:
            query = QueryRequest.parse(request.body)
            result = self.service.ask(query)
            return JsonResponse(result.payload(), status=ApiStatus.OK)
        except ApiError as exc:
            return JsonResponse(exc.payload(), status=exc.status)
        except Exception:
            self.logger.exception("Unhandled query failure")
            error = InternalError()
            return JsonResponse(error.payload(), status=error.status)


class AnalysisView(TemplateView):
    template_name = TemplateName.ANALYSIS


class AnalysisDataView(View):
    store = EvaluationStore()
    multimodal = MultimodalStore()

    def get(self, request):
        payload = self.store.load()
        payload[ApiKey.MULTIMODAL] = self.multimodal.load()
        return JsonResponse(payload)


class EvaluateView(AnalysisDataView):
    pass
