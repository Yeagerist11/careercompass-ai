from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from config.api import StrictSerializer

from .models import MatchResult
from .services import stale


class MatchRequest(StrictSerializer):
    mode = serializers.ChoiceField(choices=["auto", "baseline"], default="auto")


class RankRequest(MatchRequest):
    job_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1, max_length=10)

    def validate_job_ids(self, ids):
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("Choose distinct jobs.")
        return ids


class FactorSerializer(serializers.Serializer):
    key = serializers.CharField()
    value = serializers.FloatField(allow_null=True)
    base_weight = serializers.FloatField()
    active_weight = serializers.FloatField()
    contribution = serializers.FloatField()
    reason_code = serializers.CharField()


class GapSerializer(serializers.Serializer):
    skill_id = serializers.UUIDField()
    name = serializers.CharField()
    priority = serializers.CharField()
    status = serializers.CharField()
    strength = serializers.FloatField()
    evidence_types = serializers.ListField(child=serializers.CharField())
    reason_code = serializers.CharField()


class MatchSerializer(serializers.ModelSerializer):
    job_id = serializers.UUIDField()
    job_title = serializers.CharField(source="job.title")
    company = serializers.CharField(source="job.company")
    score = serializers.DecimalField(max_digits=7, decimal_places=4, coerce_to_string=False)
    stale = serializers.SerializerMethodField()
    factors = FactorSerializer(many=True)
    gaps = GapSerializer(source="evidence_summary.gaps", many=True)
    experience = serializers.JSONField(source="evidence_summary.experience")
    semantic = serializers.JSONField(source="evidence_summary.semantic")

    class Meta:
        model = MatchResult
        fields = (
            "id",
            "job_id",
            "job_title",
            "company",
            "profile_revision",
            "job_revision",
            "as_of_month",
            "config_version",
            "taxonomy_version",
            "mode",
            "model_revision",
            "semantic_reason",
            "score",
            "factors",
            "gaps",
            "experience",
            "semantic",
            "limitations",
            "stale",
            "created_at",
        )

    @extend_schema_field(serializers.BooleanField())
    def get_stale(self, instance):
        return stale(instance)


class RankResponse(serializers.Serializer):
    mode = serializers.CharField()
    results = MatchSerializer(many=True)
    limitations = serializers.ListField(child=serializers.CharField())
