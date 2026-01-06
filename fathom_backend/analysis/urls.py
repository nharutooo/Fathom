from django.urls import path
from . import views

urlpatterns = [
    # /api/analyze というURLに来たら、views.api_analyze を呼び出す
    path('api/analyze', views.api_analyze, name='api_analyze'),
]