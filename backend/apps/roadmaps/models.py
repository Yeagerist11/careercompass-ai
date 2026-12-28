from django.db import models
from django.db.models import Q

from config.models import UUIDRecord


class LearningRoadmap(UUIDRecord):
    profile = models.ForeignKey("profiles.CandidateProfile", on_delete=models.CASCADE, related_name="roadmaps")
    job = models.ForeignKey("jobs.JobDescription", on_delete=models.CASCADE, related_name="roadmaps")
    match = models.ForeignKey("matching.MatchResult", on_delete=models.SET_NULL, null=True)
    profile_revision = models.PositiveBigIntegerField()
    job_revision = models.PositiveBigIntegerField()
    plan_version = models.CharField(max_length=40)
    generated_at = models.DateTimeField()
    status = models.CharField(max_length=15, default="active")
    hours_per_week = models.PositiveSmallIntegerField()
    preferred_weeks = models.PositiveSmallIntegerField(null=True)

    class Meta:
        ordering = ["-generated_at", "id"]
        indexes = [models.Index(fields=["profile", "status"])]
        constraints = [
            models.UniqueConstraint(fields=["profile", "job"], condition=Q(status="active"), name="one_active_roadmap"),
            models.CheckConstraint(
                condition=Q(status__in=["active", "archived"], hours_per_week__range=(1, 40))
                & (Q(preferred_weeks__isnull=True) | Q(preferred_weeks__range=(1, 52))),
                name="roadmap_preferences_valid",
            ),
        ]


class LearningTask(UUIDRecord):
    roadmap = models.ForeignKey(LearningRoadmap, on_delete=models.CASCADE, related_name="tasks")
    skill = models.ForeignKey("skills.Skill", on_delete=models.PROTECT)
    template_key = models.CharField(max_length=100)
    title = models.CharField(max_length=160)
    description = models.CharField(max_length=4000)
    week_number = models.PositiveSmallIntegerField()
    day_number = models.PositiveSmallIntegerField()
    position = models.PositiveIntegerField()
    estimated_minutes = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=15, default="pending")
    completed_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["position", "id"]
        indexes = [models.Index(fields=["roadmap", "status", "week_number", "day_number"])]
        constraints = [
            models.UniqueConstraint(fields=["roadmap", "skill", "template_key"], name="unique_roadmap_activity"),
            models.CheckConstraint(
                condition=Q(
                    week_number__gte=1, day_number__range=(1, 7), position__gte=1, estimated_minutes__range=(1, 240)
                ),
                name="learning_task_schedule_valid",
            ),
            models.CheckConstraint(
                condition=Q(status="completed", completed_at__isnull=False)
                | Q(status__in=["pending", "in_progress", "retired"], completed_at__isnull=True),
                name="learning_task_state_valid",
            ),
        ]
