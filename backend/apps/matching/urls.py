from django.urls import path

from . import views

urlpatterns = [
    path("", views.MatchList.as_view(), name="match-list"),
    path("rank/", views.RankView.as_view(), name="match-rank"),
    path("<uuid:pk>/", views.MatchDetail.as_view(), name="match-detail"),
    path("<uuid:pk>/explanation/", views.MatchDetail.as_view(), name="match-explanation"),
]
