from django.conf import settings
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q

from config.models import UUIDRecord


class EmploymentPreference(models.TextChoices):
    UNSPECIFIED = "unspecified", "Unspecified"
    REMOTE = "remote", "Remote"
    HYBRID = "hybrid", "Hybrid"
    ONSITE = "onsite", "On-site"


class CandidateProfile(UUIDRecord):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="candidate_profile")
    headline = models.CharField(max_length=160, blank=True, default="")
    summary = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    summary_source = models.ForeignKey(
        "resumes.Resume", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    location_preference = models.CharField(max_length=120, blank=True, default="")
    employment_preference = models.CharField(
        max_length=30, choices=EmploymentPreference.choices, default=EmploymentPreference.UNSPECIFIED
    )
    available_hours_per_week = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(40)]
    )
    experience_known = models.BooleanField(default=False)
    profile_confirmed_at = models.DateTimeField(null=True, blank=True)
    revision = models.PositiveBigIntegerField(default=1)
    primary_role = models.ForeignKey(
        "jobs.JobRole", on_delete=models.SET_NULL, null=True, blank=True, related_name="primary_profiles"
    )
    target_roles = models.ManyToManyField("jobs.JobRole", through="CandidateTargetRole", related_name="target_profiles")

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(revision__gte=1), name="profile_positive_revision"),
            models.CheckConstraint(
                condition=Q(available_hours_per_week__isnull=True)
                | Q(available_hours_per_week__gte=1, available_hours_per_week__lte=40),
                name="profile_hours_range",
            ),
            models.CheckConstraint(
                condition=Q(employment_preference__in=EmploymentPreference.values), name="profile_employment_preference"
            ),
        ]


class CandidateTargetRole(UUIDRecord):
    profile = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE)
    role = models.ForeignKey("jobs.JobRole", on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["profile", "role"], name="unique_profile_target_role")]


def ordered_dates(name):
    return models.CheckConstraint(
        condition=Q(start_date__isnull=True) | Q(end_date__isnull=True) | Q(end_date__gte=F("start_date")), name=name
    )


class Education(UUIDRecord):
    profile = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name="education")
    source_resume = models.ForeignKey(
        "resumes.Resume", on_delete=models.CASCADE, null=True, blank=True, related_name="education"
    )
    institution = models.CharField(max_length=200)
    qualification = models.CharField(max_length=160)
    field = models.CharField(max_length=120, blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["profile", "end_date"], name="education_profile_end_idx")]
        constraints = [ordered_dates("education_date_order")]


class WorkExperience(UUIDRecord):
    profile = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name="experience")
    source_resume = models.ForeignKey(
        "resumes.Resume", on_delete=models.CASCADE, null=True, blank=True, related_name="experience"
    )
    organization = models.CharField(max_length=200)
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["profile", "start_date"], name="experience_profile_start_idx")]
        constraints = [
            ordered_dates("experience_date_order"),
            models.CheckConstraint(
                condition=Q(is_current=False) | Q(end_date__isnull=True), name="experience_current_no_end"
            ),
        ]


class Project(UUIDRecord):
    profile = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name="projects")
    source_resume = models.ForeignKey(
        "resumes.Resume", on_delete=models.CASCADE, null=True, blank=True, related_name="projects"
    )
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    url = models.URLField(max_length=500, null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["profile", "created_at"], name="project_profile_created_idx")]
        constraints = [ordered_dates("project_date_order")]


class Certification(UUIDRecord):
    profile = models.ForeignKey(CandidateProfile, on_delete=models.CASCADE, related_name="certifications")
    source_resume = models.ForeignKey(
        "resumes.Resume", on_delete=models.CASCADE, null=True, blank=True, related_name="certifications"
    )
    name = models.CharField(max_length=160)
    issuer = models.CharField(max_length=160, blank=True, default="")
    issued_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    credential_url = models.URLField(max_length=500, null=True, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["profile", "issued_on"], name="cert_profile_issued_idx")]
        constraints = [
            models.CheckConstraint(
                condition=Q(issued_on__isnull=True) | Q(expires_on__isnull=True) | Q(expires_on__gte=F("issued_on")),
                name="certification_date_order",
            )
        ]
