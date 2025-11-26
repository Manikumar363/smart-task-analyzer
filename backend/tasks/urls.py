from django.urls import path

from .views import analyze_view, suggest_view

urlpatterns = [
    path("analyze/", analyze_view, name="tasks-analyze"),
    path("suggest/", suggest_view, name="tasks-suggest"),
]
