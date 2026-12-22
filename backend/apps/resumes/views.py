from django.conf import settings
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, serializers
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.accounts.serializers import EmptySerializer
from apps.profiles.serializers import ProfileSerializer
from apps.profiles.services import aggregate_profiles, revision_tag

from . import services
from .models import Resume, ResumeStatus
from .serializers import AnalysisSerializer, ConfirmSerializer, CorrectionSerializer, ResumeSerializer, UploadSerializer
from .storage import ResumeSizeHandler, TooLarge


class UploadThrottle(UserRateThrottle):
    scope = "resume_upload"


class ExtractThrottle(UserRateThrottle):
    scope = "resume_extract"


def analysis_response(resume):
    return Response(AnalysisSerializer({"resume": resume, "draft": resume.draft}).data)


class LimitsSerializer(serializers.Serializer):
    max_bytes = serializers.IntegerField()
    formats = serializers.ListField(child=serializers.CharField())


class LimitsView(APIView):
    @extend_schema(responses=LimitsSerializer)
    def get(self, request):
        return Response({"max_bytes": settings.RESUME_MAX_BYTES, "formats": ["pdf", "docx"]})


class ResumeList(generics.ListCreateAPIView):
    serializer_class = ResumeSerializer
    parser_classes = [MultiPartParser]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Resume.objects.none()
        return Resume.objects.filter(profile__user=self.request.user)

    def get_throttles(self):
        return [UploadThrottle()] if self.request.method == "POST" else super().get_throttles()

    @extend_schema(request=UploadSerializer, responses={201: ResumeSerializer})
    def create(self, request, *args, **kwargs):
        if int(request.META.get("CONTENT_LENGTH") or 0) > settings.RESUME_MAX_BYTES + 256 * 1024:
            raise TooLarge()
        request._request.upload_handlers.insert(0, ResumeSizeHandler(request._request))
        serializer = UploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resume = services.upload(request.user, serializer.validated_data["file"])
        return Response(ResumeSerializer(resume).data, status=201)


class AnalysisView(APIView):
    @extend_schema(responses=AnalysisSerializer)
    def get(self, request, pk):
        return analysis_response(services.owns(request.user, pk))

    @extend_schema(request=CorrectionSerializer, responses=AnalysisSerializer)
    def patch(self, request, pk):
        serializer = CorrectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return analysis_response(services.correct(request.user, pk, serializer.validated_data))


class ExtractView(APIView):
    throttle_classes = [ExtractThrottle]

    @extend_schema(request=EmptySerializer, responses=AnalysisSerializer)
    def post(self, request, pk):
        EmptySerializer(data=request.data).is_valid(raise_exception=True)
        return analysis_response(services.extract(request.user, pk))


class ConfirmResponseSerializer(serializers.Serializer):
    profile = ProfileSerializer()
    resume = ResumeSerializer()
    duplicates_skipped = serializers.IntegerField()


class ConfirmView(APIView):
    @extend_schema(
        request=ConfirmSerializer,
        responses=ConfirmResponseSerializer,
        parameters=[OpenApiParameter("If-Match", str, OpenApiParameter.HEADER, required=True)],
    )
    def post(self, request, pk):
        serializer = ConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile, resume, duplicates = services.confirm(request, pk, serializer.validated_data)
        profile = aggregate_profiles().get(pk=profile.pk)
        return Response(
            {
                "profile": ProfileSerializer(profile).data,
                "resume": ResumeSerializer(resume).data,
                "duplicates_skipped": duplicates,
            },
            headers={"ETag": revision_tag(profile)},
        )


class PendingDeleteSerializer(serializers.Serializer):
    status = serializers.CharField()


class DeleteView(APIView):
    @extend_schema(responses={204: None, 202: PendingDeleteSerializer})
    def delete(self, request, pk):
        if services.delete_resume(request.user, pk):
            return Response(status=204)
        return Response({"status": ResumeStatus.DELETING}, status=202)
