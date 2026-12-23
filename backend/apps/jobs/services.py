from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError

from apps.profiles import services as profiles
from apps.profiles.models import CandidateProfile
from apps.skills.models import Skill
from config.api import Conflict, PreconditionRequired
from ml.preprocessing.jobs import analyze_job

from .models import JobDescription, JobRequiredSkill, RequirementState


def taxonomy():
    return list(Skill.objects.filter(active=True).values("id", "slug", "name", "category", "aliases"))


def owned_jobs(user):
    return JobDescription.objects.filter(profile__user=user)


def aggregate_jobs(user):
    return owned_jobs(user).prefetch_related("requirements__skill")


def revision_tag(job):
    return f'"job:{job.revision}"'


def check_revision(request, job):
    value = request.headers.get("If-Match")
    if not value:
        raise PreconditionRequired("Current job revision is required.")
    if value != revision_tag(job):
        raise Conflict("This job changed. Reload the current version before saving.")


def lock_job(request, pk):
    profiles.lock_profile(request.user)
    job = get_object_or_404(owned_jobs(request.user).select_for_update(), pk=pk)
    check_revision(request, job)
    return job


def advance(job):
    job.revision += 1
    job.save()


@transaction.atomic
def create(user, serializer):
    profiles.lock_user(user)
    profile, _ = CandidateProfile.objects.get_or_create(user=user)
    if profile.jobs.count() >= 100:
        raise ValidationError({"body": ["Keep at most 100 saved jobs. Delete an older job first."]})
    return serializer.save(profile=profile)


def invalidate_requirements(job):
    job.requirements.all().delete()
    job.requirements_state = RequirementState.DRAFT
    job.min_experience_months = None
    for key in (
        "experience_context",
        "responsibilities",
        "education",
        "certifications",
        "extracted_title",
        "extractor_version",
    ):
        setattr(job, key, "")
    job.domain_keywords = []
    job.extraction_warnings = []


@transaction.atomic
def extract(request, pk):
    job = lock_job(request, pk)
    draft = analyze_job(job.body, taxonomy())
    requirements = draft.pop("requirements")
    job.requirements.all().delete()
    JobRequiredSkill.objects.bulk_create([JobRequiredSkill(job=job, **item) for item in requirements])
    for key, value in draft.items():
        setattr(job, key, value)
    job.requirements_state = RequirementState.DRAFT
    advance(job)
    return job


@transaction.atomic
def confirm(request, pk, data):
    job = lock_job(request, pk)
    previous = {item.skill_id: item.source_excerpt for item in job.requirements.all()}
    job.requirements.all().delete()
    requirements = data.pop("requirements")
    JobRequiredSkill.objects.bulk_create(
        [
            JobRequiredSkill(
                job=job,
                skill=item["skill"],
                priority=item["priority"],
                confirmed=True,
                source_excerpt=previous.get(item["skill"].pk, "Added during user review"),
            )
            for item in requirements
        ]
    )
    for key, value in data.items():
        setattr(job, key, value)
    job.requirements_state = RequirementState.CONFIRMED
    advance(job)
    return job
