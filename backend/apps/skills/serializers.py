from rest_framework import serializers

from config.api import StrictSerializer

from .models import CandidateSkill, Proficiency, Skill


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "slug", "name", "category", "active")


class EvidenceSerializer(serializers.ModelSerializer):
    resume_id = serializers.UUIDField(allow_null=True, default=None)
    attempt_id = serializers.UUIDField(allow_null=True, default=None)

    class Meta:
        model = CandidateSkill
        fields = ("id", "source_type", "confirmation_state", "proficiency", "note", "resume_id", "attempt_id")


class EvidenceSummarySerializer(serializers.Serializer):
    skill = SkillSerializer()
    strength = serializers.FloatField(default=0.75)
    status = serializers.CharField(default="self_reported")
    evidence = serializers.SerializerMethodField()
    assessment_score = serializers.FloatField(allow_null=True, default=None)

    def get_evidence(self, instance) -> list[dict]:
        return [EvidenceSerializer(instance).data]


class AddSkillSerializer(StrictSerializer):
    skill_id = serializers.PrimaryKeyRelatedField(source="skill", queryset=Skill.objects.filter(active=True))
    proficiency = serializers.ChoiceField(choices=Proficiency.choices, required=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class EditSkillSerializer(StrictSerializer):
    proficiency = serializers.ChoiceField(choices=Proficiency.choices, required=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)
