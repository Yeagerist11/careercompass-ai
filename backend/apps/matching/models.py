from django.db import models
from django.db.models import Q

from config.models import UUIDRecord


class MatchMode(models.TextChoices):
    BASELINE = "baseline", "Rule-based baseline"
    SEMANTIC = "semantic", "Hybrid semantic"


class MatchResult(UUIDRecord):
    profile = models.ForeignKey("profiles.CandidateProfile", on_delete=models.CASCADE, related_name="matches")
    job = models.ForeignKey("jobs.JobDescription", on_delete=models.CASCADE, related_name="matches")
    profile_revision = models.PositiveBigIntegerField()
    job_revision = models.PositiveBigIntegerField()
    as_of_month = models.DateField()
    config_version = models.CharField(max_length=80)
    taxonomy_version = models.CharField(max_length=40)
    mode = models.CharField(max_length=20, choices=MatchMode.choices)
    model_revision = models.CharField(max_length=160, blank=True, default="")
    semantic_reason = models.CharField(max_length=80, blank=True, default="")
    score = models.DecimalField(max_digits=7, decimal_places=4)
    factors = models.JSONField()
    evidence_summary = models.JSONField()
    limitations = models.JSONField(default=list)

    class Meta:
        ordering = ["-created_at", "id"]
        indexes = [models.Index(fields=["profile", "job", "-created_at"], name="match_profile_job_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(score__gte=0, score__lte=100), name="match_score_range"),
            models.CheckConstraint(
                condition=Q(mode=MatchMode.BASELINE, model_revision="")
                | (Q(mode=MatchMode.SEMANTIC) & ~Q(model_revision="")),
                name="match_mode_model_valid",
            ),
            models.UniqueConstraint(
                fields=[
                    "profile",
                    "job",
                    "profile_revision",
                    "job_revision",
                    "as_of_month",
                    "config_version",
                    "taxonomy_version",
                    "mode",
                    "model_revision",
                    "semantic_reason",
                ],
                name="unique_match_snapshot",
            ),
        ]
