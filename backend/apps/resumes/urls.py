from django.urls import path

from . import views

urlpatterns = [
    path("", views.ResumeList.as_view(), name="resume-list"),
    path("limits/", views.LimitsView.as_view(), name="resume-limits"),
    path("<uuid:pk>/", views.DeleteView.as_view(), name="resume-delete"),
    path("<uuid:pk>/analysis/", views.AnalysisView.as_view(), name="resume-analysis"),
    path("<uuid:pk>/extract/", views.ExtractView.as_view(), name="resume-extract"),
    path("<uuid:pk>/confirm/", views.ConfirmView.as_view(), name="resume-confirm"),
]
