import hashlib
import json

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException

from apps.jobs.models import JobDescription, RequirementState
from apps.jobs.services import taxonomy
from apps.profiles import services as profiles
from config.api import Conflict
from ml.embeddings.config import MODEL_REVISION
from ml.embeddings.encoder import semantic_similarity
from ml.matching.representation import PROJECTION_VERSION, Candidate, Evidence, Job, Requirement, Work, safe_projection
from ml.scoring.config import load_scoring_config
from ml.scoring.engine import SCORER_VERSION, TAXONOMY_VERSION, score_match

from .models import MatchResult


class UnprocessableMatch(APIException):
    status_code = 422
    default_code = "match_unavailable"


def current_month():
    return timezone.now().date().replace(day=1)


def config_version(config=None):
    config = config or load_scoring_config()
    digest = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:10]
    return f"{config['version']}:{SCORER_VERSION}:{PROJECTION_VERSION}:{digest}"


def candidate_representation(profile):
    evidence = []
    for item in profile.skill_evidence.all():
        if not item.skill.active:
            continue
        source = f"resume_{item.confirmation_state}" if item.source_type == "resume" else item.source_type
        evidence.append(
            Evidence(
                str(item.skill_id),
                item.strength,
                (source,),
            )
        )
    return Candidate(
        evidence=tuple(evidence),
        work=tuple(
            Work(item.title, item.description, item.start_date, item.end_date, item.is_current)
            for item in profile.experience.all()
        ),
        experience_known=profile.experience_known,
        summary=profile.summary,
        projects=tuple(f"{item.title}\n{item.description}" for item in profile.projects.all()),
        education=tuple(f"{item.qualification} {item.field}" for item in profile.education.all()),
        certifications=tuple(item.name for item in profile.certifications.all()),
    )


def job_representation(job):
    requirements = tuple(
        Requirement(str(item.skill_id), item.skill.name, item.priority)
        for item in job.requirements.all()
        if item.confirmed and item.skill.active
    )
    return Job(
        requirements,
        job.min_experience_months,
        job.experience_context,
        job.responsibilities,
        job.role.title if job.role else "",
        job.education,
        job.certifications,
    )


def owned_matches(user):
    return MatchResult.objects.filter(profile__user=user).select_related("job", "profile")


def stale(result):
    return (
        result.profile_revision != result.profile.revision
        or result.job_revision != result.job.revision
        or result.as_of_month != current_month()
        or result.config_version != config_version()
        or result.taxonomy_version != TAXONOMY_VERSION
        or (result.mode == "semantic" and result.model_revision != MODEL_REVISION)
    )


def compute_semantic(candidate, job, catalog):
    texts = candidate.projection_texts()
    if sum(len(text) for text in texts) > 100_000:
        return None, "safe_projection_limit", 0, 0
    excluded = {requirement.skill_id for requirement in job.requirements}
    left = safe_projection(texts, excluded, catalog)
    right = safe_projection((job.responsibilities,), excluded, catalog)
    value, reason = semantic_similarity(left, right)
    return value, reason, len(left), len(right)


def calculate(user, ids, requested_mode="auto", *, ranking=False, persist=True):
    month = current_month()
    config = load_scoring_config()
    with transaction.atomic():
        profile = profiles.lock_profile(user)
        if not profile.profile_confirmed_at:
            raise UnprocessableMatch("Review and confirm your candidate profile in My Profile before matching.")
        jobs = [
            get_object_or_404(JobDescription.objects.select_for_update().filter(profile=profile), pk=pk) for pk in ids
        ]
        profile = profiles.aggregate_profiles().get(pk=profile.pk)
        candidate = candidate_representation(profile)
        if not (candidate.evidence or candidate.work or candidate.projects):
            raise UnprocessableMatch("Record skills, work experience or projects before matching.")
        specs = []
        revisions = []
        for job in jobs:
            if job.requirements_state != RequirementState.CONFIRMED:
                raise UnprocessableMatch("Review and confirm each job's requirements before calculating compatibility.")
            spec = job_representation(job)
            if not spec.requirements:
                raise UnprocessableMatch("Select at least one active confirmed skill requirement.")
            specs.append(spec)
            revisions.append(job.revision)
        profile_revision = profile.revision
    catalog = taxonomy()
    semantics = (
        [compute_semantic(candidate, job, catalog) for job in specs]
        if requested_mode == "auto"
        else [(None, "baseline_requested", 0, 0) for _ in specs]
    )
    ranking_limitations = []
    if ranking and len(semantics) > 1 and requested_mode == "auto" and any(value is None for value, *_ in semantics):
        reasons = sorted({reason for value, reason, _, _ in semantics if value is None})
        ranking_limitations.append(
            f"A common baseline is used for every job because semantic inference was unavailable for at least one ({', '.join(reasons)})."
        )
        semantics = [(None, "ranking_common_baseline", left, right) for _, _, left, right in semantics]
    scores = [
        score_match(candidate, job, month, catalog, value, reason, config)
        for job, (value, reason, _, _) in zip(specs, semantics, strict=True)
    ]
    results = []
    with transaction.atomic():
        current = profiles.lock_profile(user)
        if (
            current.revision != profile_revision
            or not current.profile_confirmed_at
            or current_month() != month
            or config_version() != config_version(config)
        ):
            raise Conflict("Your profile or the scoring month changed during calculation. Recalculate compatibility.")
        for job_id, revision, result, semantic in zip(ids, revisions, scores, semantics, strict=True):
            job = get_object_or_404(JobDescription.objects.select_for_update().filter(profile=current), pk=job_id)
            if job.revision != revision or job.requirements_state != RequirementState.CONFIRMED:
                raise Conflict("A job changed during calculation. Recalculate compatibility.")
            identity = dict(
                profile=current,
                job=job,
                profile_revision=profile_revision,
                job_revision=revision,
                as_of_month=month,
                config_version=config_version(config),
                taxonomy_version=TAXONOMY_VERSION,
                mode=result["mode"],
                model_revision=MODEL_REVISION if result["mode"] == "semantic" else "",
                semantic_reason=result["semantic_reason"],
            )
            data = {
                "score": result["score"],
                "factors": result["factors"],
                "evidence_summary": {
                    "gaps": result["gaps"],
                    "experience": result["experience"],
                    "semantic": {"candidate_phrases": semantic[2], "job_phrases": semantic[3]},
                },
                "limitations": result["limitations"],
            }
            if persist:
                snapshot, _ = MatchResult.objects.get_or_create(**identity, defaults=data)
            else:
                snapshot = MatchResult(**identity, **data)
            results.append(snapshot)
    results.sort(key=lambda item: (-item.score, item.job.title.casefold(), str(item.job_id)))
    return results, ranking_limitations
