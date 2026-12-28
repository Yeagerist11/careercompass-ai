from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.matching.serializers import GapSerializer
from config.api import StrictSerializer

from . import services
from .catalog import CATALOG
from .models import LearningRoadmap, LearningTask


class Generate(StrictSerializer):
    job_id = serializers.UUIDField()
    match_id = serializers.UUIDField()
    hours_per_week = serializers.IntegerField(min_value=1, max_value=40, required=False)
    preferred_weeks = serializers.IntegerField(min_value=1, max_value=52, required=False, allow_null=True)


class TaskUpdate(StrictSerializer):
    status = serializers.ChoiceField(choices=["pending", "in_progress", "completed"], required=False)
    completed = serializers.BooleanField(required=False)

    def validate(self, attrs):
        if len(attrs) != 1:
            raise serializers.ValidationError("Provide either status or completed.")
        if "completed" in attrs:
            return {"status": "completed" if attrs["completed"] else "pending"}
        return attrs


class TaskSerializer(serializers.ModelSerializer):
    skill_id = serializers.UUIDField()
    skill_name = serializers.CharField(source="skill.name")
    curated = serializers.SerializerMethodField()

    def get_curated(self, task) -> bool:
        return task.skill.slug in CATALOG

    class Meta:
        model = LearningTask
        fields = (
            "id",
            "skill_id",
            "skill_name",
            "curated",
            "template_key",
            "title",
            "description",
            "week_number",
            "day_number",
            "position",
            "estimated_minutes",
            "status",
            "completed_at",
        )


class Progress(serializers.Serializer):
    completed = serializers.IntegerField()
    total = serializers.IntegerField()
    percent = serializers.FloatField(allow_null=True)


class ProgressResponse(Progress):
    stale = serializers.BooleanField()


class TaskResponse(serializers.Serializer):
    task = TaskSerializer()
    progress = Progress()


class Recommendation(serializers.Serializer):
    skill_id = serializers.UUIDField()
    name = serializers.CharField()
    priority = serializers.CharField()
    reassessment = serializers.BooleanField()


class RoadmapSerializer(serializers.ModelSerializer):
    job_id = serializers.UUIDField()
    job_title = serializers.CharField(source="job.title")
    match_id = serializers.UUIDField(allow_null=True)
    stale = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    tasks = serializers.SerializerMethodField()
    recommendations = serializers.SerializerMethodField()
    gaps = serializers.SerializerMethodField()
    estimated_weeks = serializers.SerializerMethodField()

    def get_stale(self, plan) -> bool:
        return services.outdated(plan)

    @extend_schema_field(Progress)
    def get_progress(self, plan):
        return services.progress(plan.tasks.all())

    @extend_schema_field(TaskSerializer(many=True))
    def get_tasks(self, plan):
        return TaskSerializer([task for task in plan.tasks.all() if task.status != "retired"], many=True).data

    @extend_schema_field(Recommendation(many=True))
    def get_recommendations(self, plan):
        return services.recommendations(plan)

    @extend_schema_field(GapSerializer(many=True))
    def get_gaps(self, plan) -> list[dict]:
        if not plan.match:
            return []
        return [row for row in plan.match.evidence_summary["gaps"] if row["status"] != "matched"]

    def get_estimated_weeks(self, plan) -> int:
        return max(
            (task.week_number for task in plan.tasks.all() if task.status in ("pending", "in_progress")), default=0
        )

    class Meta:
        model = LearningRoadmap
        fields = (
            "id",
            "job_id",
            "job_title",
            "match_id",
            "profile_revision",
            "job_revision",
            "status",
            "stale",
            "generated_at",
            "hours_per_week",
            "preferred_weeks",
            "estimated_weeks",
            "tasks",
            "progress",
            "recommendations",
            "gaps",
        )
