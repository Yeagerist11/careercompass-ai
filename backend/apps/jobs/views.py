from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.accounts.serializers import EmptySerializer

from . import services
from .models import JobDescription
from .serializers import ConfirmRequirementsSerializer, JobSerializer

JOB_REVISION = OpenApiParameter(
    "If-Match", str, OpenApiParameter.HEADER, required=True, description='Current job ETag, e.g. "job:1".'
)


def job_response(job, status=200):
    job = JobDescription.objects.prefetch_related("requirements__skill").get(pk=job.pk)
    return Response(JobSerializer(job).data, status=status, headers={"ETag": services.revision_tag(job)})


class JobList(generics.ListCreateAPIView):
    serializer_class = JobSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return JobDescription.objects.none()
        query = services.aggregate_jobs(self.request.user)
        role_id = self.request.query_params.get("role_id")
        if role_id:
            from rest_framework import serializers

            query = query.filter(role_id=serializers.UUIDField().run_validation(role_id))
        return query

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return job_response(services.create(request.user, serializer), 201)


class JobDetail(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = JobSerializer
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return JobDescription.objects.none()
        return services.aggregate_jobs(self.request.user)

    def retrieve(self, request, *args, **kwargs):
        return job_response(self.get_object())

    @extend_schema(parameters=[JOB_REVISION])
    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        job = services.lock_job(request, kwargs["pk"])
        serializer = self.get_serializer(job, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        reset = any(
            key in serializer.validated_data and serializer.validated_data[key] != getattr(job, key)
            for key in ("body", "title", "role")
        )
        job = serializer.save()
        if reset:
            services.invalidate_requirements(job)
        services.advance(job)
        return job_response(job)

    @extend_schema(parameters=[JOB_REVISION])
    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        services.lock_job(request, kwargs["pk"]).delete()
        return Response(status=204)


class ExtractThrottle(UserRateThrottle):
    scope = "job_extract"


class ExtractView(APIView):
    throttle_classes = [ExtractThrottle]

    @extend_schema(request=EmptySerializer, responses=JobSerializer, parameters=[JOB_REVISION])
    def post(self, request, pk):
        EmptySerializer(data=request.data).is_valid(raise_exception=True)
        return job_response(services.extract(request, pk))


class ConfirmView(APIView):
    @extend_schema(request=ConfirmRequirementsSerializer, responses=JobSerializer, parameters=[JOB_REVISION])
    def put(self, request, pk):
        serializer = ConfirmRequirementsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return job_response(services.confirm(request, pk, serializer.validated_data))
