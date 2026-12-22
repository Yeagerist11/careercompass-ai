from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.jobs.models import JobRole
from apps.skills.serializers import EvidenceSummarySerializer
from config.api import StrictModelSerializer, StrictSerializer

from .models import CandidateProfile, Certification, Education, Project, WorkExperience


class DatedSerializer(StrictModelSerializer):
    source_resume_id = serializers.UUIDField(read_only=True, allow_null=True)

    def value(self, attrs, name):
        return attrs.get(name, getattr(self.instance, name, None))

    def validate(self, attrs):
        start = self.value(attrs, "start_date")
        end = self.value(attrs, "end_date")
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": ["End date must be on or after the start date."]})
        return attrs


class EducationSerializer(DatedSerializer):
    class Meta:
        model = Education
        fields = ("id", "institution", "qualification", "field", "start_date", "end_date", "source_resume_id")
        read_only_fields = ("id",)


class ExperienceSerializer(DatedSerializer):
    class Meta:
        model = WorkExperience
        fields = (
            "id",
            "organization",
            "title",
            "description",
            "start_date",
            "end_date",
            "is_current",
            "source_resume_id",
        )
        read_only_fields = ("id",)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        start = self.value(attrs, "start_date")
        if start and start > timezone.localdate():
            raise serializers.ValidationError({"start_date": ["Start date cannot be in the future."]})
        if self.value(attrs, "is_current") and self.value(attrs, "end_date"):
            raise serializers.ValidationError({"end_date": ["Current experience cannot have an end date."]})
        return attrs


def http_url(value):
    if value and not value.lower().startswith(("https://", "http://")):
        raise serializers.ValidationError("Use a valid HTTP or HTTPS URL.")
    return value


class ProjectSerializer(DatedSerializer):
    url = serializers.URLField(max_length=500, required=False, allow_blank=True, allow_null=True, validators=[http_url])

    class Meta:
        model = Project
        fields = ("id", "title", "description", "url", "start_date", "end_date", "source_resume_id")
        read_only_fields = ("id",)


class CertificationSerializer(StrictModelSerializer):
    source_resume_id = serializers.UUIDField(read_only=True, allow_null=True)
    credential_url = serializers.URLField(
        max_length=500, required=False, allow_blank=True, allow_null=True, validators=[http_url]
    )

    class Meta:
        model = Certification
        fields = ("id", "name", "issuer", "issued_on", "expires_on", "credential_url", "source_resume_id")
        read_only_fields = ("id",)

    def validate(self, attrs):
        issued = attrs.get("issued_on", getattr(self.instance, "issued_on", None))
        expires = attrs.get("expires_on", getattr(self.instance, "expires_on", None))
        if issued and expires and expires < issued:
            raise serializers.ValidationError({"expires_on": ["Expiry must be on or after the issue date."]})
        return attrs


class ProfileSerializer(StrictModelSerializer):
    primary_role_id = serializers.PrimaryKeyRelatedField(
        source="primary_role", queryset=JobRole.objects.filter(active=True), allow_null=True, required=False
    )
    target_role_ids = serializers.PrimaryKeyRelatedField(
        source="target_roles", queryset=JobRole.objects.filter(active=True), many=True, required=False
    )
    education = EducationSerializer(many=True, read_only=True)
    experience = ExperienceSerializer(many=True, read_only=True)
    projects = ProjectSerializer(many=True, read_only=True)
    certifications = CertificationSerializer(many=True, read_only=True)
    skills = serializers.SerializerMethodField()
    summary_source_id = serializers.UUIDField(read_only=True, allow_null=True)

    @extend_schema_field(EvidenceSummarySerializer(many=True))
    def get_skills(self, instance) -> list[dict]:
        groups = {}
        for evidence in instance.skill_evidence.all():
            groups.setdefault(evidence.skill_id, []).append(evidence)
        return [EvidenceSummarySerializer(group).data for group in groups.values()]

    class Meta:
        model = CandidateProfile
        fields = (
            "id",
            "revision",
            "headline",
            "summary",
            "summary_source_id",
            "location_preference",
            "employment_preference",
            "available_hours_per_week",
            "experience_known",
            "profile_confirmed_at",
            "primary_role_id",
            "target_role_ids",
            "education",
            "experience",
            "projects",
            "certifications",
            "skills",
        )
        read_only_fields = ("id", "revision", "profile_confirmed_at")

    def validate(self, attrs):
        primary = attrs.get("primary_role", getattr(self.instance, "primary_role", None))
        roles = attrs.get("target_roles")
        if roles is None:
            roles = list(self.instance.target_roles.all()) if self.instance else []
        if len(roles) > 10 or len({role.pk for role in roles}) != len(roles):
            raise serializers.ValidationError({"target_role_ids": ["Choose up to 10 distinct roles."]})
        if primary and primary not in roles:
            raise serializers.ValidationError({"primary_role_id": ["Primary role must be among target roles."]})
        return attrs


class ConfirmProfileSerializer(StrictSerializer):
    experience_known = serializers.BooleanField()
