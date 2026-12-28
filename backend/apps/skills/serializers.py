from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from config.api import StrictSerializer

from .models import CandidateSkill, Proficiency, Skill


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "slug", "name", "category", "active")


class EvidenceSerializer(serializers.ModelSerializer):
    resume_id = serializers.UUIDField(allow_null=True)
    attempt_id = serializers.UUIDField(allow_null=True, default=None)

    class Meta:
        model = CandidateSkill
        fields = ("id", "source_type", "confirmation_state", "proficiency", "note", "resume_id", "attempt_id")


class EvidenceSummarySerializer(serializers.Serializer):
    skill = serializers.SerializerMethodField()
    strength = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    evidence = serializers.SerializerMethodField()
    assessment_score = serializers.SerializerMethodField()

    def get_assessment_score(self, instance) -> float | None:
        values = instance if isinstance(instance, list) else [instance]
        return max((float(item.attempt.score) for item in values if item.source_type == "assessment"), default=None)

    def get_evidence(self, instance) -> list[dict]:
        return EvidenceSerializer(instance if isinstance(instance, list) else [instance], many=True).data

    @extend_schema_field(SkillSerializer)
    def get_skill(self, instance) -> dict:
        return SkillSerializer((instance[0] if isinstance(instance, list) else instance).skill).data

    def get_strength(self, instance) -> float:
        values = instance if isinstance(instance, list) else [instance]
        return max(item.strength for item in values)

    def get_status(self, instance) -> str:
        values = instance if isinstance(instance, list) else [instance]
        if any(item.source_type == "assessment" for item in values):
            return "assessment_demonstrated"
        return "self_reported" if any(item.source_type == "manual" for item in values) else "resume_reported"


class AddSkillSerializer(StrictSerializer):
    skill_id = serializers.PrimaryKeyRelatedField(source="skill", queryset=Skill.objects.filter(active=True))
    proficiency = serializers.ChoiceField(choices=Proficiency.choices, required=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class EditSkillSerializer(StrictSerializer):
    proficiency = serializers.ChoiceField(choices=Proficiency.choices, required=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)
