from django.urls import path

from apps.matching.views import MatchView

from . import views

urlpatterns = [
    path("", views.JobList.as_view(), name="job-list"),
    path("<uuid:pk>/", views.JobDetail.as_view(), name="job-detail"),
    path("<uuid:pk>/extract/", views.ExtractView.as_view(), name="job-extract"),
    path("<uuid:pk>/requirements/", views.ConfirmView.as_view(), name="job-confirm"),
    path("<uuid:pk>/match/", MatchView.as_view(), name="job-match"),
]
