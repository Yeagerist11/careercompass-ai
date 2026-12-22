from django.db import models
from django.db.models import Q

from config.models import UUIDRecord


class ResumeStatus(models.TextChoices):
    UPLOADED = "uploaded", "Uploaded"
    EXTRACTING = "extracting", "Extracting"
    DRAFT = "draft", "Draft"
    CONFIRMED = "confirmed", "Confirmed"
    FAILED = "failed", "Failed"
    DELETING = "deleting", "Deleting"


class Resume(UUIDRecord):
    profile = models.ForeignKey("profiles.CandidateProfile", on_delete=models.CASCADE, related_name="resumes")
    storage_key = models.CharField(max_length=255, unique=True, editable=False)
    original_name = models.CharField(max_length=255)
    media_type = models.CharField(max_length=80)
    size_bytes = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=20, choices=ResumeStatus.choices, default=ResumeStatus.UPLOADED)
    analysis_revision = models.PositiveBigIntegerField(default=0)
    extracted_text = models.TextField(null=True)
    draft = models.JSONField(null=True)
    extraction_version = models.CharField(max_length=80, blank=True)
    error_code = models.CharField(max_length=60, blank=True)
    warnings = models.JSONField(default=list)
    last_attempt_at = models.DateTimeField(null=True)
    confirmation_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["-created_at", "id"]
        indexes = [
            models.Index(fields=["profile", "created_at"], name="resume_profile_created_idx"),
            models.Index(fields=["status", "last_attempt_at"], name="resume_status_attempt_idx"),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(size_bytes__gte=1, size_bytes__lte=5242880), name="resume_size_range"),
            models.CheckConstraint(condition=Q(status__in=ResumeStatus.values), name="resume_status_valid"),
        ]


class ExtractionSlot(models.Model):
    """Two seeded, database-locked admission slots across API workers."""

    resume = models.OneToOneField(Resume, on_delete=models.SET_NULL, null=True)
    expires_at = models.DateTimeField(null=True)
