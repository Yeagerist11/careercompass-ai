"""Read-only, revision-bound scenarios for a selection of saved jobs."""

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assessments.models import Assessment
from config.api import Conflict
from ml.scoring.engine import REQUIRED_GAP_LIMITATION, simulate

from . import services
from .serializers import FactorSerializer, GapSerializer, RankRequest
from .views import MatchThrottle


class SimulationRequest(RankRequest):
    job_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1, max_length=5)
    hypothetical_skill_ids = serializers.ListField(child=serializers.UUIDField(), max_length=20)
    demonstrated_skill_ids = serializers.ListField(child=serializers.UUIDField(), max_length=20, default=list)
    profile_revision = serializers.IntegerField(min_value=1, required=False)
    job_revisions = serializers.DictField(child=serializers.IntegerField(min_value=1), required=False)

    def validate(self, attrs):
        selected = attrs["hypothetical_skill_ids"]
        demonstrated = attrs["demonstrated_skill_ids"]
        if len(set(selected)) != len(selected) or len(set(demonstrated)) != len(demonstrated):
            raise serializers.ValidationError("Choose each skill only once.")
        if not set(demonstrated) <= set(selected):
            raise serializers.ValidationError("Demonstrated scenarios must be among the selected skills.")
        if "job_revisions" in attrs and set(attrs["job_revisions"]) != {str(pk) for pk in attrs["job_ids"]}:
            raise serializers.ValidationError("Provide revisions for exactly the selected jobs.")
        return attrs


class ScenarioState(serializers.Serializer):
    score = serializers.FloatField()
    factors = FactorSerializer(many=True)
    gaps = GapSerializer(many=True)
    limitations = serializers.ListField(child=serializers.CharField())


class Simulation(serializers.Serializer):
    job_id = serializers.UUIDField()
    job_title = serializers.CharField()
    profile_revision = serializers.IntegerField()
    job_revision = serializers.IntegerField()
    as_of_month = serializers.DateField()
    mode = serializers.CharField()
    config_version = serializers.CharField()
    model_revision = serializers.CharField(allow_blank=True)
    before = ScenarioState()
    after = ScenarioState()
    delta = serializers.FloatField()
    hypothetical_skills = serializers.ListField(child=serializers.UUIDField())
    assumptions = serializers.ListField(child=serializers.CharField())


class SimulationResponse(serializers.Serializer):
    mode = serializers.CharField()
    results = Simulation(many=True)
    assessment_skill_ids = serializers.ListField(child=serializers.UUIDField())
    limitations = serializers.ListField(child=serializers.CharField())


def compare(snapshot, improvements):
    rows = snapshot.evidence_summary["gaps"]
    score, factors, updated = simulate(rows, snapshot.factors, improvements)
    applied = [row["skill_id"] for row in updated if "hypothetical" in row["evidence_types"]]
    limitations = list(snapshot.limitations)
    if REQUIRED_GAP_LIMITATION in limitations and all(
        row["status"] == "matched" for row in updated if row["priority"] == "required"
    ):
        limitations.remove(REQUIRED_GAP_LIMITATION)
    return {
        "job_id": snapshot.job_id,
        "job_title": snapshot.job.title,
        "profile_revision": snapshot.profile_revision,
        "job_revision": snapshot.job_revision,
        "as_of_month": snapshot.as_of_month,
        "mode": snapshot.mode,
        "config_version": snapshot.config_version,
        "model_revision": snapshot.model_revision,
        "before": {
            "score": snapshot.score,
            "factors": snapshot.factors,
            "gaps": rows,
            "limitations": snapshot.limitations,
        },
        "after": {"score": score, "factors": factors, "gaps": updated, "limitations": limitations},
        "delta": score - snapshot.score,
        "hypothetical_skills": applied,
        "assumptions": [
            "Selected skills reach at least 0.75 reported strength or 1.00 for a hypothetical assessment pass.",
            "Semantic similarity and experience stay fixed, including unavailable factors.",
            "These compatibility scores are hypothetical and do not predict hiring.",
        ],
    }


class SimulatorView(APIView):
    throttle_classes = [MatchThrottle]

    @extend_schema(request=SimulationRequest, responses=SimulationResponse)
    def post(self, request):
        serializer = SimulationRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        snapshots, limitations = services.calculate(
            request.user, data["job_ids"], data["mode"], ranking=True, persist=False
        )
        revisions = {str(s.job_id): s.job_revision for s in snapshots}
        if (
            data.get("profile_revision", snapshots[0].profile_revision) != snapshots[0].profile_revision
            or data.get("job_revisions", revisions) != revisions
        ):
            raise Conflict("The profile or job changed. Reload the current scores before simulating.")
        selected = {str(pk) for pk in data["hypothetical_skill_ids"]}
        demonstrated = {str(pk) for pk in data["demonstrated_skill_ids"]}
        rows = [row for snapshot in snapshots for row in snapshot.evidence_summary["gaps"]]
        supported = {
            str(pk)
            for pk in Assessment.objects.filter(
                active=True, skill__active=True, questions__isnull=False, skill_id__in=[row["skill_id"] for row in rows]
            ).values_list("skill_id", flat=True)
        }
        eligible = {row["skill_id"] for row in rows if row["status"] != "matched"}
        assessable = {row["skill_id"] for row in rows if row["strength"] < 1} & supported
        if not demonstrated <= assessable or not (selected - demonstrated) <= eligible:
            raise serializers.ValidationError(
                {
                    "hypothetical_skill_ids": [
                        "Select only current gaps or supported skills with insufficient assessment evidence."
                    ]
                }
            )
        improvements = {pk: 1.0 if pk in demonstrated else 0.75 for pk in selected}
        results = [compare(snapshot, improvements) for snapshot in snapshots]
        return Response(
            SimulationResponse(
                {
                    "mode": snapshots[0].mode,
                    "results": results,
                    "assessment_skill_ids": sorted(assessable),
                    "limitations": limitations,
                }
            ).data
        )
