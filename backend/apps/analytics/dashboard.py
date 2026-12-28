"""Owner-scoped, read-only dashboard projections."""

from django.db.models import Avg, Count, OuterRef, Q, Subquery
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assessments.models import Assessment, AssessmentAttempt
from apps.jobs.services import owned_jobs
from apps.matching.gaps import prioritized
from apps.matching.services import candidate_representation, owned_matches, stale
from apps.profiles.services import aggregate_profiles
from apps.resumes.models import ResumeStatus
from apps.roadmaps import services as roadmaps
from ml.matching.representation import merge_evidence
from ml.scoring.engine import gap_status


class ProfileSummary(serializers.Serializer):
    revision = serializers.IntegerField()
    primary_role = serializers.CharField(allow_null=True)
    confirmed = serializers.BooleanField()
    personal = serializers.BooleanField()
    education = serializers.BooleanField()
    experience = serializers.BooleanField()
    skill_count = serializers.IntegerField()
    demonstrated = serializers.IntegerField()
    reported = serializers.IntegerField()
    unverified = serializers.IntegerField()


class ResumeSummary(serializers.Serializer):
    id = serializers.UUIDField()
    original_name = serializers.CharField()
    status = serializers.CharField()
    created_at = serializers.DateTimeField()
    skill_count = serializers.IntegerField(allow_null=True)
    checks_passed = serializers.IntegerField(allow_null=True)
    checks_total = serializers.IntegerField(allow_null=True)


class JobSummary(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    company = serializers.CharField()
    state = serializers.CharField()
    score = serializers.FloatField(allow_null=True)
    mode = serializers.CharField(allow_null=True)
    stale = serializers.BooleanField()
    matched_at = serializers.DateTimeField(allow_null=True)


class PriorityGap(serializers.Serializer):
    skill_id = serializers.UUIDField()
    name = serializers.CharField()
    priority = serializers.CharField()
    status = serializers.CharField()
    assessed = serializers.BooleanField()
    improvement_points = serializers.FloatField()


class AttemptSummary(serializers.Serializer):
    skill_name = serializers.CharField()
    score = serializers.FloatField()
    passed = serializers.BooleanField()
    submitted_at = serializers.DateTimeField()


class AssessmentSummary(serializers.Serializer):
    attempts = serializers.IntegerField()
    submitted = serializers.IntegerField()
    passed = serializers.IntegerField()
    average_score = serializers.FloatField(allow_null=True)
    recent = AttemptSummary(many=True)


class PlanSummary(serializers.Serializer):
    job_id = serializers.UUIDField()
    job_title = serializers.CharField()
    stale = serializers.BooleanField()
    completed = serializers.IntegerField()
    total = serializers.IntegerField()
    percent = serializers.FloatField(allow_null=True)


class DashboardSerializer(serializers.Serializer):
    profile = ProfileSummary(allow_null=True)
    latest_resume = ResumeSummary(allow_null=True)
    jobs = JobSummary(many=True)
    current_match = JobSummary(allow_null=True)
    recommended_matches = JobSummary(many=True)
    priority_gaps = PriorityGap(many=True)
    skills = serializers.DictField(child=serializers.IntegerField(), allow_null=True)
    assessment_summary = AssessmentSummary()
    roadmaps = PlanSummary(many=True)


def profile_summary(profile):
    merged = merge_evidence(candidate_representation(profile).evidence)
    return {
        "revision": profile.revision,
        "primary_role": profile.primary_role.title if profile.primary_role else None,
        "confirmed": bool(profile.profile_confirmed_at),
        "personal": bool(profile.headline.strip() and profile.summary.strip()),
        "education": bool(profile.education.all()),
        "experience": bool(profile.experience.all() or profile.projects.all() or profile.experience_known),
        "skill_count": len(merged),
        "demonstrated": sum(item.strength == 1 for item in merged.values()),
        "reported": sum(item.strength == 0.75 for item in merged.values()),
        "unverified": sum(gap_status(item.strength) == "partial" for item in merged.values()),
    }


def latest_resume(profile):
    resume = profile.resumes.exclude(status=ResumeStatus.DELETING).first()
    if not resume:
        return None
    draft = resume.draft
    checks = draft.get("quality", []) if draft else []
    return {
        "id": resume.pk,
        "original_name": resume.original_name,
        "status": resume.status,
        "created_at": resume.created_at,
        "skill_count": len(draft.get("skills", [])) if draft else None,
        "checks_passed": sum(check["passed"] for check in checks) if checks else None,
        "checks_total": len(checks) if checks else None,
    }


def job_summary(user, profile):
    matches = owned_matches(user).filter(job__profile=profile)
    latest = matches.filter(job_id=OuterRef("job_id")).values("pk")[:1]
    results = {match.job_id: match for match in matches.filter(pk=Subquery(latest))}
    jobs = []
    current = []
    for job in owned_jobs(user):
        match = results.get(job.pk)
        row = {
            "id": job.pk,
            "title": job.title,
            "company": job.company,
            "state": job.requirements_state,
            "score": match.score if match else None,
            "mode": match.mode if match else None,
            "stale": stale(match) if match else False,
            "matched_at": match.created_at if match else None,
        }
        jobs.append(row)
        if match and not row["stale"]:
            current.append(row)
    if not current:
        return {"jobs": jobs, "current_match": None, "recommended_matches": [], "priority_gaps": [], "skills": None}
    current.sort(key=lambda row: row["matched_at"], reverse=True)
    target = next(
        (
            row
            for row in current
            if profile.primary_role_id and results[row["id"]].job.role_id == profile.primary_role_id
        ),
        current[0],
    )
    comparable = [row for row in current if row["mode"] == target["mode"]]
    comparable.sort(key=lambda row: (-row["score"], row["title"].casefold(), str(row["id"])))
    rows = prioritized(results[target["id"]])
    supported = {
        str(pk)
        for pk in Assessment.objects.filter(active=True, skill__active=True, questions__isnull=False).values_list(
            "skill_id", flat=True
        )
    }
    gaps = [{**row, "assessed": row["skill_id"] in supported} for row in rows if row["status"] != "matched"]
    skills = {status: sum(row["status"] == status for row in rows) for status in ("matched", "partial", "missing")}
    skills["demonstrated"] = sum(row["strength"] == 1 for row in rows)
    return {
        "jobs": jobs,
        "current_match": target,
        "recommended_matches": comparable[:3],
        "priority_gaps": gaps[:5],
        "skills": skills,
    }


def assessment_summary(profile):
    attempts = AssessmentAttempt.objects.filter(profile=profile)
    summary = attempts.aggregate(
        attempts=Count("id"),
        submitted=Count("id", filter=Q(status="submitted")),
        passed=Count("id", filter=Q(passed=True)),
        average_score=Avg("score"),
    )
    recent = attempts.filter(status="submitted").select_related("assessment__skill").order_by("-submitted_at", "id")[:3]
    summary["recent"] = [
        {
            "skill_name": row.assessment.skill.name,
            "score": row.score,
            "passed": row.passed,
            "submitted_at": row.submitted_at,
        }
        for row in recent
    ]
    return summary


def dashboard(user):
    profile = aggregate_profiles().select_related("primary_role").filter(user=user).first()
    if not profile:
        return {
            "profile": None,
            "latest_resume": None,
            "jobs": [],
            "current_match": None,
            "recommended_matches": [],
            "priority_gaps": [],
            "skills": None,
            "assessment_summary": {"attempts": 0, "submitted": 0, "passed": 0, "average_score": None, "recent": []},
            "roadmaps": [],
        }
    plans = roadmaps.owned(user).filter(job__profile=profile)
    return {
        "profile": profile_summary(profile),
        "latest_resume": latest_resume(profile),
        **job_summary(user, profile),
        "assessment_summary": assessment_summary(profile),
        "roadmaps": [
            {
                "job_id": plan.job_id,
                "job_title": plan.job.title,
                "stale": roadmaps.outdated(plan),
                **roadmaps.progress(plan.tasks.all()),
            }
            for plan in plans
        ],
    }


class DashboardView(APIView):
    @extend_schema(responses=DashboardSerializer)
    def get(self, request):
        return Response(DashboardSerializer(dashboard(request.user)).data)
