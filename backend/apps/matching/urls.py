from django.urls import path

from . import views
from .gaps import CommonGapView, GapPreviewView, GapView

urlpatterns = [
    path("", views.MatchList.as_view(), name="match-list"),
    path("rank/", views.RankView.as_view(), name="match-rank"),
    path("gaps/common/", CommonGapView.as_view(), name="common-gaps"),
    path("<uuid:pk>/gaps/", GapView.as_view(), name="match-gaps"),
    path("<uuid:pk>/gaps/priorities/", GapView.as_view(priorities_only=True), name="gap-priorities"),
    path("<uuid:pk>/gaps/preview/", GapPreviewView.as_view(), name="gap-preview"),
    path("<uuid:pk>/", views.MatchDetail.as_view(), name="match-detail"),
    path("<uuid:pk>/explanation/", views.MatchDetail.as_view(), name="match-explanation"),
]
