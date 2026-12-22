from rest_framework import serializers

from apps.profiles.serializers import (
    CertificationSerializer,
    EducationSerializer,
    ExperienceSerializer,
    ProjectSerializer,
)
from apps.skills.models import Skill
from config.api import StrictSerializer

from .models import Resume

RECORD_SERIALIZERS = {
    "education": EducationSerializer,
    "experience": ExperienceSerializer,
    "projects": ProjectSerializer,
    "certifications": CertificationSerializer,
}


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = (
            "id",
            "original_name",
            "media_type",
            "size_bytes",
            "status",
            "analysis_revision",
            "error_code",
            "extraction_version",
            "created_at",
            "last_attempt_at",
            "warnings",
        )


class UploadSerializer(StrictSerializer):
    file = serializers.FileField(allow_empty_file=False)


class AnalysisSerializer(serializers.Serializer):
    resume = ResumeSerializer()
    draft = serializers.JSONField(allow_null=True)


class PersonalSerializer(StrictSerializer):
    name = serializers.CharField(max_length=160, allow_blank=True)
    email = serializers.EmailField(max_length=254, allow_blank=True)
    phone = serializers.CharField(max_length=40, allow_blank=True)


class DraftSkillSerializer(StrictSerializer):
    skill_id = serializers.PrimaryKeyRelatedField(queryset=Skill.objects.filter(active=True))


class CorrectionSerializer(StrictSerializer):
    analysis_revision = serializers.IntegerField(min_value=0)
    personal = PersonalSerializer(required=False)
    summary = serializers.CharField(max_length=4000, allow_blank=True, required=False)
    education = EducationSerializer(many=True, required=False, max_length=30)
    experience = ExperienceSerializer(many=True, required=False, max_length=30)
    projects = ProjectSerializer(many=True, required=False, max_length=30)
    certifications = CertificationSerializer(many=True, required=False, max_length=30)
    skills = DraftSkillSerializer(many=True, max_length=100, required=False)


class SelectedSkillSerializer(DraftSkillSerializer):
    include = serializers.BooleanField(default=True)
    confirmation_state = serializers.ChoiceField(choices=["draft", "confirmed"], default="confirmed")


class CopySerializer(StrictSerializer):
    kind = serializers.ChoiceField(choices=[*RECORD_SERIALIZERS, "skills"])
    index = serializers.IntegerField(min_value=0, max_value=99)


class ConfirmSerializer(StrictSerializer):
    analysis_revision = serializers.IntegerField(min_value=1)
    education = EducationSerializer(many=True, max_length=30, required=False, default=list)
    experience = ExperienceSerializer(many=True, max_length=30, required=False, default=list)
    projects = ProjectSerializer(many=True, max_length=30, required=False, default=list)
    certifications = CertificationSerializer(many=True, max_length=30, required=False, default=list)
    skills = SelectedSkillSerializer(many=True, max_length=100, required=False, default=list)
    include_summary = serializers.BooleanField(default=False)
    copy_to_manual = CopySerializer(many=True, max_length=100, required=False, default=list)

    def validate(self, attrs):
        ids = [item["skill_id"].pk for item in attrs["skills"]]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError({"skills": ["Select each canonical skill only once."]})
        for copy in attrs["copy_to_manual"]:
            values = attrs[copy["kind"]]
            if copy["index"] >= len(values) or (
                copy["kind"] == "skills"
                and (not values[copy["index"]]["include"] or values[copy["index"]]["confirmation_state"] != "confirmed")
            ):
                raise serializers.ValidationError({"copy_to_manual": ["Choose an included, confirmed record."]})
        return attrs
