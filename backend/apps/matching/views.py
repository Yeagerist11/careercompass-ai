from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, serializers
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from ml.embeddings.config import MODEL_REVISION
from ml.scoring.engine import TAXONOMY_VERSION

from . import services
from .models import MatchResult
from .serializers import MatchRequest, MatchSerializer, RankRequest, RankResponse


class MatchThrottle(UserRateThrottle):
    scope = "job_match"


class MatchView(APIView):
    throttle_classes = [MatchThrottle]

    @extend_schema(request=MatchRequest, responses=MatchSerializer)
    def post(self, request, pk):
        serializer = MatchRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        results, _ = services.calculate(request.user, [pk], serializer.validated_data["mode"])
        return Response(MatchSerializer(results[0]).data)


class RankView(APIView):
    throttle_classes = [MatchThrottle]

    @extend_schema(request=RankRequest, responses=RankResponse)
    def post(self, request):
        serializer = RankRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        results, limitations = services.calculate(
            request.user, serializer.validated_data["job_ids"], serializer.validated_data["mode"], ranking=True
        )
        return Response(
            {"mode": results[0].mode, "results": MatchSerializer(results, many=True).data, "limitations": limitations}
        )


class MatchList(generics.ListAPIView):
    serializer_class = MatchSerializer

    @extend_schema(
        parameters=[
            OpenApiParameter("job_id", str),
            OpenApiParameter("mode", str, enum=["baseline", "semantic"]),
            OpenApiParameter("current_only", bool),
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return MatchResult.objects.none()
        query = services.owned_matches(self.request.user)
        job_id = self.request.query_params.get("job_id")
        mode = self.request.query_params.get("mode")
        if job_id:
            query = query.filter(job_id=serializers.UUIDField().run_validation(job_id))
        if mode:
            query = query.filter(mode=serializers.ChoiceField(choices=["baseline", "semantic"]).run_validation(mode))
        if self.request.query_params.get("current_only", "false").lower() == "true":
            query = query.filter(
                profile_revision=F("profile__revision"),
                job_revision=F("job__revision"),
                as_of_month=services.current_month(),
                config_version=services.config_version(),
                taxonomy_version=TAXONOMY_VERSION,
            ).filter(Q(mode="baseline") | Q(model_revision=MODEL_REVISION))
        return query


class MatchDetail(APIView):
    @extend_schema(responses=MatchSerializer)
    def get(self, request, pk):
        return Response(MatchSerializer(get_object_or_404(services.owned_matches(request.user), pk=pk)).data)
