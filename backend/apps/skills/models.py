from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from config.models import UUIDRecord


class SkillCategory(models.TextChoices):
    LANGUAGE = "language", "Language"
    FRAMEWORK = "framework", "Framework"
    DATABASE = "database", "Database"
    TOOL = "tool", "Tool"
    CLOUD = "cloud", "Cloud"
    METHOD = "method", "Method"
    DOMAIN = "domain", "Domain"
    SOFT = "soft", "Soft skill"


class Proficiency(models.TextChoices):
    UNSPECIFIED = "unspecified", "Unspecified"
    BEGINNER = "beginner", "Beginner"
    INTERMEDIATE = "intermediate", "Intermediate"
    ADVANCED = "advanced", "Advanced"


def validate_aliases(value):
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValidationError("Aliases must be a list of nonempty strings.")


class Skill(UUIDRecord):
    slug = models.SlugField(max_length=100, unique=True)
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=30, choices=SkillCategory.choices)
    aliases = models.JSONField(default=list, blank=True, validators=[validate_aliases])
    taxonomy_version = models.CharField(max_length=40, default="v1")
    active = models.BooleanField(default=True)
    source_ref = models.CharField(max_length=200, null=True, blank=True)
    parent = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["name", "id"]
        indexes = [models.Index(fields=["category", "active"], name="skill_category_active_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(category__in=SkillCategory.values), name="skill_category_valid")
        ]


class CandidateSkill(UUIDRecord):
    profile = models.ForeignKey("profiles.CandidateProfile", on_delete=models.CASCADE, related_name="skill_evidence")
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT)
    source_type = models.CharField(max_length=20, default="manual", editable=False)
    attempt = models.ForeignKey(
        "assessments.AssessmentAttempt", on_delete=models.CASCADE, null=True, blank=True, related_name="skill_evidence"
    )
    resume = models.ForeignKey(
        "resumes.Resume", on_delete=models.CASCADE, null=True, blank=True, related_name="skill_evidence"
    )
    confirmation_state = models.CharField(max_length=20, default="confirmed", editable=False)
    proficiency = models.CharField(max_length=20, choices=Proficiency.choices, default=Proficiency.UNSPECIFIED)
    note = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["profile", "skill"], name="candidate_skill_profile_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "skill"], condition=Q(source_type="manual"), name="unique_manual_skill"
            ),
            models.CheckConstraint(
                condition=(
                    Q(source_type="manual", confirmation_state="confirmed", resume__isnull=True, attempt__isnull=True)
                    | Q(
                        source_type="resume",
                        confirmation_state__in=["draft", "confirmed"],
                        resume__isnull=False,
                        attempt__isnull=True,
                        proficiency="unspecified",
                    )
                    | Q(
                        source_type="assessment",
                        confirmation_state="assessed",
                        resume__isnull=True,
                        attempt__isnull=False,
                        proficiency="unspecified",
                    )
                ),
                name="skill_source_evidence_valid",
            ),
            models.UniqueConstraint(
                fields=["profile", "skill", "resume"], condition=Q(source_type="resume"), name="unique_resume_skill"
            ),
            models.CheckConstraint(condition=Q(proficiency__in=Proficiency.values), name="skill_proficiency_valid"),
            models.UniqueConstraint(
                fields=["profile", "skill", "attempt"],
                condition=Q(source_type="assessment"),
                name="unique_assessment_skill",
            ),
        ]

    @property
    def strength(self):
        if self.source_type == "assessment":
            return self.attempt.strength
        return 0.75 if self.confirmation_state == "confirmed" else 0.5
