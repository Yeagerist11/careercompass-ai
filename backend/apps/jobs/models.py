from django.core.validators import MaxLengthValidator, MinLengthValidator
from django.db import models
from django.db.models import Q

from config.models import UUIDRecord


class JobRole(UUIDRecord):
    slug = models.SlugField(max_length=100, unique=True)
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    active = models.BooleanField(default=True, db_index=True)
    source_ref = models.CharField(max_length=200, null=True, blank=True)

    class Meta:
        ordering = ["title", "id"]


class RequirementState(models.TextChoices):
    DRAFT = "draft", "Draft"
    CONFIRMED = "confirmed", "Confirmed"


class EmploymentType(models.TextChoices):
    UNSPECIFIED = "unspecified", "Unspecified"
    FULL_TIME = "full_time", "Full-time"
    PART_TIME = "part_time", "Part-time"
    CONTRACT = "contract", "Contract"
    INTERNSHIP = "internship", "Internship"
    OTHER = "other", "Other"


class WorkLocation(models.TextChoices):
    UNSPECIFIED = "unspecified", "Unspecified"
    REMOTE = "remote", "Remote"
    HYBRID = "hybrid", "Hybrid"
    ONSITE = "onsite", "On-site"


class JobDescription(UUIDRecord):
    profile = models.ForeignKey("profiles.CandidateProfile", on_delete=models.CASCADE, related_name="jobs")
    role = models.ForeignKey(JobRole, on_delete=models.SET_NULL, null=True, blank=True)
    title = models.CharField(max_length=160)
    company = models.CharField(max_length=160, blank=True, default="")
    body = models.TextField(validators=[MinLengthValidator(20), MaxLengthValidator(20000)])
    employment_type = models.CharField(
        max_length=20, choices=EmploymentType.choices, default=EmploymentType.UNSPECIFIED
    )
    location = models.CharField(max_length=160, blank=True, default="")
    workplace = models.CharField(max_length=20, choices=WorkLocation.choices, default=WorkLocation.UNSPECIFIED)
    requirements_state = models.CharField(
        max_length=20, choices=RequirementState.choices, default=RequirementState.DRAFT
    )
    min_experience_months = models.PositiveIntegerField(null=True, blank=True)
    experience_context = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    responsibilities = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    education = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    certifications = models.TextField(blank=True, default="", validators=[MaxLengthValidator(4000)])
    extracted_title = models.CharField(max_length=160, blank=True, default="")
    domain_keywords = models.JSONField(default=list)
    extraction_warnings = models.JSONField(default=list)
    revision = models.PositiveBigIntegerField(default=1)
    extractor_version = models.CharField(max_length=80, blank=True, default="")

    class Meta:
        ordering = ["-updated_at", "id"]
        indexes = [
            models.Index(fields=["profile", "updated_at"], name="job_profile_updated_idx"),
            models.Index(fields=["profile", "role"], name="job_profile_role_idx"),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(revision__gte=1), name="job_positive_revision"),
            models.CheckConstraint(
                condition=Q(min_experience_months__isnull=True) | Q(min_experience_months__lte=600),
                name="job_experience_range",
            ),
            models.CheckConstraint(
                condition=Q(requirements_state__in=RequirementState.values), name="job_requirement_state_valid"
            ),
            models.CheckConstraint(
                condition=Q(employment_type__in=EmploymentType.values), name="job_employment_type_valid"
            ),
            models.CheckConstraint(condition=Q(workplace__in=WorkLocation.values), name="job_workplace_valid"),
        ]


class Priority(models.TextChoices):
    REQUIRED = "required", "Required"
    PREFERRED = "preferred", "Preferred"
    UNSPECIFIED = "unspecified", "Needs review"


class JobRequiredSkill(UUIDRecord):
    job = models.ForeignKey(JobDescription, on_delete=models.CASCADE, related_name="requirements")
    skill = models.ForeignKey("skills.Skill", on_delete=models.PROTECT)
    priority = models.CharField(max_length=15, choices=Priority.choices, default=Priority.UNSPECIFIED)
    confirmed = models.BooleanField(default=False)
    source_excerpt = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        ordering = ["priority", "skill__name", "id"]
        indexes = [models.Index(fields=["job", "priority"], name="job_skill_priority_idx")]
        constraints = [
            models.UniqueConstraint(fields=["job", "skill"], name="unique_job_required_skill"),
            models.CheckConstraint(condition=Q(priority__in=Priority.values), name="job_skill_priority_valid"),
            models.CheckConstraint(
                condition=Q(confirmed=False) | Q(priority__in=[Priority.REQUIRED, Priority.PREFERRED]),
                name="confirmed_job_skill_classified",
            ),
        ]
