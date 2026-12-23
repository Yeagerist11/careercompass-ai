"""Read-only skill-gap analysis over existing match evidence and current saved jobs."""

from collections import Counter
from math import fsum

from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.jobs.models import JobRequiredSkill
from apps.profiles.models import CandidateProfile
from apps.profiles.services import lock_profile
from config.api import Conflict, StrictSerializer
from ml.matching.representation import merge_evidence
from ml.scoring.engine import gap_status, weighted_factors

from .services import candidate_representation, owned_matches, stale


class GapRowSerializer(serializers.Serializer):
    skill_id = serializers.UUIDField()
    name = serializers.CharField()
    priority = serializers.CharField()
    status = serializers.CharField()
    classification = serializers.CharField()
    strength = serializers.FloatField()
    evidence_types = serializers.ListField(child=serializers.CharField())
    reason_code = serializers.CharField()
    improvement_points = serializers.FloatField()


class GapResponseSerializer(serializers.Serializer):
    results = GapRowSerializer(many=True)
    stale = serializers.BooleanField()


def prioritized(snapshot):
    rows = snapshot.evidence_summary["gaps"]
    counts = Counter(row["priority"] for row in rows)
    weights = {factor["key"]: factor["active_weight"] for factor in snapshot.factors}
    return [
        {
            **row,
            "classification": "unverified" if row["status"] == "partial" else row["status"],
            "improvement_points": round(
                100 * weights[row["priority"]] * max(0, 0.75 - row["strength"]) / counts[row["priority"]], 4
            ),
        }
        for row in rows
    ]


class GapView(APIView):
    priorities_only = False

    @extend_schema(
        responses=GapResponseSerializer,
        parameters=[
            OpenApiParameter("status", str, enum=["matched", "missing", "partial", "unverified"]),
            OpenApiParameter("priority", str, enum=["required", "preferred"]),
        ],
    )
    def get(self, request, pk):
        snapshot = get_object_or_404(owned_matches(request.user), pk=pk)
        status = request.query_params.get("status")
        priority = request.query_params.get("priority")
        if status is not None:
            status = serializers.ChoiceField(choices=["matched", "missing", "partial", "unverified"]).run_validation(
                status
            )
        if priority is not None:
            priority = serializers.ChoiceField(choices=["required", "preferred"]).run_validation(priority)
        rows = prioritized(snapshot)
        if self.priorities_only:
            rows = [row for row in rows if row["status"] != "matched"]
        if status:
            rows = [row for row in rows if row["status"] == ("partial" if status == "unverified" else status)]
        if priority:
            rows = [row for row in rows if row["priority"] == priority]
        return Response({"results": rows, "stale": stale(snapshot)})


class PreviewRequest(StrictSerializer):
    skill_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1, max_length=20)

    def validate_skill_ids(self, values):
        if len(set(values)) != len(values):
            raise ValidationError("Select distinct skills.")
        return values


class PreviewResponse(serializers.Serializer):
    before = serializers.FloatField()
    after = serializers.FloatField()
    delta = serializers.FloatField()
    mode = serializers.CharField()
    factors = serializers.JSONField()


class GapPreviewView(APIView):
    @extend_schema(request=PreviewRequest, responses=PreviewResponse)
    @transaction.atomic
    def post(self, request, pk):
        snapshot = get_object_or_404(owned_matches(request.user), pk=pk)
        profile = lock_profile(request.user)
        snapshot = get_object_or_404(owned_matches(request.user), pk=snapshot.pk, profile=profile)
        if stale(snapshot):
            raise Conflict("Recalculate the outdated match before previewing improvement.")
        serializer = PreviewRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        selected = {str(value) for value in serializer.validated_data["skill_ids"]}
        rows = snapshot.evidence_summary["gaps"]
        eligible = {r["skill_id"] for r in rows if r["status"] != "matched"}
        if not selected <= eligible:
            raise ValidationError({"skill_ids": ["Choose only missing or unverified requirements in this match."]})
        values = {f["key"]: f["value"] for f in snapshot.factors}
        reasons = {f["key"]: f["reason_code"] for f in snapshot.factors}
        weights = {f["key"]: round(f["base_weight"] * 100) for f in snapshot.factors}
        for priority in ("required", "preferred"):
            group = [
                max(0.75, r["strength"]) if r["skill_id"] in selected else r["strength"]
                for r in rows
                if r["priority"] == priority
            ]
            if group:
                values[priority] = fsum(group) / len(group)
        after, factors = weighted_factors(values, reasons, weights)
        return Response(
            {
                "before": float(snapshot.score),
                "after": float(after),
                "delta": float(after - snapshot.score),
                "mode": snapshot.mode,
                "factors": factors,
            }
        )


class CommonJobSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    priority = serializers.CharField()


class CommonGapSerializer(serializers.Serializer):
    skill_id = serializers.UUIDField()
    name = serializers.CharField()
    status = serializers.CharField()
    classification = serializers.CharField()
    strength = serializers.FloatField()
    required_jobs = serializers.IntegerField()
    preferred_jobs = serializers.IntegerField()
    jobs = CommonJobSerializer(many=True)


class CommonGapResponse(serializers.Serializer):
    jobs = serializers.IntegerField()
    results = CommonGapSerializer(many=True)


class CommonGapView(APIView):
    @extend_schema(responses=CommonGapResponse)
    @transaction.atomic
    def get(self, request):
        if not CandidateProfile.objects.filter(user=request.user).exists():
            return Response({"jobs": 0, "results": []})
        profile = lock_profile(request.user)
        evidence = merge_evidence(candidate_representation(profile).evidence)
        requirements = JobRequiredSkill.objects.filter(
            job__profile=profile, job__requirements_state="confirmed", confirmed=True, skill__active=True
        ).select_related("skill", "job")
        jobs = set()
        results = {}
        for requirement in requirements:
            jobs.add(requirement.job_id)
            skill_id = str(requirement.skill_id)
            found = evidence.get(skill_id)
            strength = found.strength if found else 0
            if gap_status(strength) == "matched":
                continue
            row = results.setdefault(
                skill_id,
                {
                    "skill_id": skill_id,
                    "name": requirement.skill.name,
                    "status": gap_status(strength),
                    "classification": "unverified" if strength else "missing",
                    "strength": strength,
                    "required_jobs": 0,
                    "preferred_jobs": 0,
                    "jobs": [],
                },
            )
            row[f"{requirement.priority}_jobs"] += 1
            row["jobs"].append(
                {"id": str(requirement.job_id), "title": requirement.job.title, "priority": requirement.priority}
            )
        return Response(
            {
                "jobs": len(jobs),
                "results": sorted(
                    results.values(),
                    key=lambda row: (
                        -row["required_jobs"],
                        -len(row["jobs"]),
                        row["strength"],
                        row["name"].casefold(),
                        row["skill_id"],
                    ),
                ),
            }
        )
