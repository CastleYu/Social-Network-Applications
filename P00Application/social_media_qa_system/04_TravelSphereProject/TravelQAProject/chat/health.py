from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views import View

from .constants import ApiKey, ApiState, ApiStatus, Sql
from .models import QuestionAnswer


class HealthView(View):
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute(Sql.SELECT_ONE)
                cursor.fetchone()
            payload = {
                ApiKey.STATUS: ApiState.OK,
                ApiKey.SERVICE: ApiState.OK,
                ApiKey.DATABASE: ApiState.OK,
                ApiKey.QA_COUNT: QuestionAnswer.objects.count(),
            }
            return JsonResponse(payload, status=ApiStatus.OK)
        except DatabaseError:
            payload = {
                ApiKey.STATUS: ApiState.ERROR,
                ApiKey.SERVICE: ApiState.OK,
                ApiKey.DATABASE: ApiState.ERROR,
            }
            return JsonResponse(payload, status=ApiStatus.ERROR)
