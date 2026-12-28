from django.urls import path

from . import views

urlpatterns = [
    path("", views.RoadmapList.as_view(), name="roadmap-list"),
    path("generate/", views.GenerateView.as_view(), name="roadmap-generate"),
    path("<uuid:pk>/", views.RoadmapDetail.as_view(), name="roadmap-detail"),
    path("<uuid:pk>/progress/", views.ProgressView.as_view(), name="roadmap-progress"),
    path("<uuid:pk>/tasks/<uuid:task_id>/", views.TaskView.as_view(), name="roadmap-task"),
]
