from rest_framework import serializers

from apps.skills.models import Skill
from apps.skills.serializers import SkillSerializer
from config.api import StrictModelSerializer, StrictSerializer

from .models import JobDescription, JobRequiredSkill, JobRole, Priority


class RequirementSerializer(serializers.ModelSerializer):
    skill = SkillSerializer()
    skill_id = serializers.UUIDField()

    class Meta:
        model = JobRequiredSkill
        fields = ("id", "skill_id", "skill", "priority", "confirmed", "source_excerpt")


class JobSerializer(StrictModelSerializer):
    role_id = serializers.PrimaryKeyRelatedField(
        source="role", queryset=JobRole.objects.filter(active=True), allow_null=True, required=False
    )
    requirements = RequirementSerializer(many=True, read_only=True)

    class Meta:
        model = JobDescription
        fields = (
            "id",
            "title",
            "company",
            "body",
            "role_id",
            "employment_type",
            "location",
            "workplace",
            "requirements_state",
            "min_experience_months",
            "experience_context",
            "responsibilities",
            "education",
            "certifications",
            "extracted_title",
            "domain_keywords",
            "extraction_warnings",
            "revision",
            "extractor_version",
            "requirements",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "requirements_state",
            "min_experience_months",
            "experience_context",
            "responsibilities",
            "education",
            "certifications",
            "extracted_title",
            "domain_keywords",
            "extraction_warnings",
            "revision",
            "extractor_version",
            "created_at",
            "updated_at",
        )


class SelectedRequirementSerializer(StrictSerializer):
    skill_id = serializers.PrimaryKeyRelatedField(source="skill", queryset=Skill.objects.filter(active=True))
    priority = serializers.ChoiceField(choices=[Priority.REQUIRED, Priority.PREFERRED])


class ConfirmRequirementsSerializer(StrictSerializer):
    requirements = SelectedRequirementSerializer(many=True, min_length=1, max_length=100)
    min_experience_months = serializers.IntegerField(min_value=0, max_value=600, allow_null=True)
    experience_context = serializers.CharField(max_length=4000, allow_blank=True)
    responsibilities = serializers.CharField(max_length=4000, allow_blank=True)
    education = serializers.CharField(max_length=4000, allow_blank=True, required=False)
    certifications = serializers.CharField(max_length=4000, allow_blank=True, required=False)

    def validate(self, attrs):
        requirements = [entry["skill"].pk for entry in attrs["requirements"]]
        if len(requirements) != len(set(requirements)):
            raise serializers.ValidationError({"requirements": ["Select each canonical skill once."]})
        if attrs["min_experience_months"] and not attrs["experience_context"].strip():
            raise serializers.ValidationError(
                {"experience_context": ["Specify the relevant work context for this experience requirement."]}
            )
        return attrs
