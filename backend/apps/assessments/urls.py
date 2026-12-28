from django.urls import path

from . import views

urlpatterns = [
    path("assessments/", views.Catalog.as_view(), name="assessment-catalog"),
    path("assessments/<uuid:pk>/start/", views.Start.as_view(), name="assessment-start"),
    path("assessment-attempts/", views.History.as_view(), name="assessment-history"),
    path("assessment-attempts/<uuid:pk>/", views.Detail.as_view(), name="assessment-detail"),
    path("assessment-attempts/<uuid:pk>/submit/", views.Submit.as_view(), name="assessment-submit"),
    path("assessment-attempts/<uuid:pk>/result/", views.Result.as_view(), name="assessment-result"),
]
