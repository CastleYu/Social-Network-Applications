from django.urls import path

from .constants import Route, RouteName
from .health import HealthView
from . import views

urlpatterns = [
    path(Route.CHAT, views.ChatView.as_view(), name=RouteName.CHAT),
    path(Route.RESPONSE, views.QueryView.as_view(), name=RouteName.RESPONSE),
    path(Route.HEALTH, HealthView.as_view(), name=RouteName.HEALTH),
    path(Route.ANALYSIS, views.AnalysisView.as_view(), name=RouteName.ANALYSIS),
    path(Route.ANALYSIS_DATA, views.AnalysisDataView.as_view(), name=RouteName.ANALYSIS_DATA),
    path(Route.EVALUATE, views.EvaluateView.as_view(), name=RouteName.EVALUATE),
]
