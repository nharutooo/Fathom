from django.urls import path
from . import views
from analysis import views

urlpatterns = [
    # /api/analyze というURLに来たら、views.api_analyze を呼び出す
    path('api/analyze', views.api_analyze, name='api_analyze'),
    
    path('api/analyze-image', views.analyze_image, name='analyze_image'),
    
    path('api/analyze-ela', views.analyze_ela, name='analyze_ela'),
    
    path('api/analyze-video', views.analyze_video, name='analyze_video'),
]