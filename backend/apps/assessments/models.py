from datetime import timedelta

from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from config.models import UUIDRecord


class Assessment(UUIDRecord):
    skill = models.ForeignKey("skills.Skill", on_delete=models.PROTECT)
    title = models.CharField(max_length=160)
    version = models.PositiveIntegerField(default=1)
    description = models.TextField(blank=True)
    active = models.BooleanField(default=True)
    partial_threshold = models.DecimalField(max_digits=5, decimal_places=2, default=50)
    pass_threshold = models.DecimalField(max_digits=5, decimal_places=2, default=80)
    duration_minutes = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["skill", "active"])]
        constraints = [
            models.UniqueConstraint(fields=["skill", "version"], name="assessment_skill_version"),
            models.CheckConstraint(
                condition=Q(
                    version__gte=1,
                    partial_threshold__gt=0,
                    pass_threshold__lte=100,
                    partial_threshold__lt=F("pass_threshold"),
                ),
                name="assessment_thresholds_valid",
            ),
            models.CheckConstraint(
                condition=Q(duration_minutes__isnull=True) | Q(duration_minutes__range=(1, 60)),
                name="assessment_duration_valid",
            ),
        ]


class Question(UUIDRecord):
    assessment = models.ForeignKey(Assessment, related_name="questions", on_delete=models.CASCADE)
    prompt = models.CharField(max_length=1000)
    options = models.JSONField()
    correct_option_key = models.CharField(max_length=20)
    explanation = models.TextField()
    position = models.PositiveSmallIntegerField()
    topic = models.CharField(max_length=100)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["assessment", "position"], name="assessment_question_position"),
            models.CheckConstraint(condition=Q(position__gt=0), name="question_position_positive"),
        ]


class AssessmentAttempt(UUIDRecord):
    profile = models.ForeignKey(
        "profiles.CandidateProfile", on_delete=models.CASCADE, related_name="assessment_attempts"
    )
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT)
    status = models.CharField(max_length=15, default="started")
    question_order = models.JSONField()
    total_count = models.PositiveSmallIntegerField()
    submitted_at = models.DateTimeField(null=True)
    correct_count = models.PositiveSmallIntegerField(null=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    passed = models.BooleanField(null=True)
    profile_revision = models.PositiveBigIntegerField(null=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["profile", "-submitted_at"])]
        constraints = [
            models.UniqueConstraint(
                fields=["profile", "assessment"], condition=Q(status="started"), name="one_started_assessment"
            ),
            models.CheckConstraint(condition=Q(total_count__gt=0), name="attempt_nonempty"),
            models.CheckConstraint(
                condition=(
                    Q(
                        status="submitted",
                        submitted_at__isnull=False,
                        score__isnull=False,
                        score__range=(0, 100),
                        correct_count__isnull=False,
                        correct_count__lte=F("total_count"),
                        passed__isnull=False,
                        profile_revision__isnull=False,
                    )
                    | Q(
                        status__in=["started", "expired"],
                        submitted_at__isnull=True,
                        score__isnull=True,
                        correct_count__isnull=True,
                        passed__isnull=True,
                        profile_revision__isnull=True,
                    )
                ),
                name="attempt_result_valid",
            ),
        ]

    @property
    def expired(self):
        minutes = self.assessment.duration_minutes
        return self.status == "expired" or (
            self.status == "started"
            and minutes is not None
            and timezone.now() >= self.created_at + timedelta(minutes=minutes)
        )

    @property
    def strength(self):
        if self.passed:
            return 1.0
        return 0.5 if self.score is not None and self.score >= self.assessment.partial_threshold else 0.0


class AssessmentAnswer(UUIDRecord):
    attempt = models.ForeignKey(AssessmentAttempt, related_name="answers", on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    selected_option_key = models.CharField(max_length=20)
    is_correct = models.BooleanField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["attempt", "question"], name="one_answer_per_question")]
