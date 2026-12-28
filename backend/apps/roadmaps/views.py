from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.profiles.services import lock_profile
from config.api import Conflict

from . import services
from .serializers import Generate, ProgressResponse, RoadmapSerializer, TaskResponse, TaskUpdate


class GenerateView(APIView):
    @extend_schema(request=Generate, responses=RoadmapSerializer)
    def post(self, request):
        payload = Generate(data=request.data)
        payload.is_valid(raise_exception=True)
        plan = services.generate(request.user, **payload.validated_data)
        return Response(RoadmapSerializer(plan).data)


class RoadmapList(generics.ListAPIView):
    serializer_class = RoadmapSerializer

    def get_queryset(self):
        plans = services.owned(self.request.user)
        job_id = self.request.query_params.get("job_id")
        if job_id:
            plans = plans.filter(job_id=serializers.UUIDField().run_validation(job_id))
        return plans


class RoadmapDetail(generics.RetrieveAPIView):
    serializer_class = RoadmapSerializer

    def get_queryset(self):
        return services.owned(self.request.user)


class ProgressView(APIView):
    @extend_schema(responses=ProgressResponse)
    def get(self, request, pk):
        plan = get_object_or_404(services.owned(request.user), pk=pk)
        return Response({**services.progress(plan.tasks.all()), "stale": services.outdated(plan)})


class TaskView(APIView):
    @extend_schema(request=TaskUpdate, responses=TaskResponse)
    @transaction.atomic
    def patch(self, request, pk, task_id):
        profile = lock_profile(request.user)
        plan = get_object_or_404(services.owned(request.user), pk=pk, profile=profile)
        tasks = list(plan.tasks.all())
        task = next((row for row in tasks if row.pk == task_id), None)
        if not task:
            raise Http404
        if task.status == "retired":
            raise Conflict("This activity was retired when the roadmap changed.")
        payload = TaskUpdate(data=request.data)
        payload.is_valid(raise_exception=True)
        status = payload.validated_data["status"]
        if status != task.status:
            task.status = status
            task.completed_at = timezone.now() if status == "completed" else None
            task.save(update_fields=["status", "completed_at", "updated_at"])
        return Response(TaskResponse({"task": task, "progress": services.progress(tasks)}).data)
