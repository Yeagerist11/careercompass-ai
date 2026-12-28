from django.contrib.auth import get_user_model
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

from config.api import Conflict, PreconditionRequired

from .models import CandidateProfile


def aggregate_profiles():
    return CandidateProfile.objects.prefetch_related(
        "target_roles",
        "education",
        "experience",
        "projects",
        "certifications",
        "skill_evidence__skill",
        "skill_evidence__attempt__assessment",
    )


def lock_user(user):
    if (
        not get_user_model()
        .objects.select_for_update()
        .filter(pk=user.pk, is_active=True, deletion_pending=False)
        .exists()
    ):
        raise AuthenticationFailed("Account is unavailable.")


def lock_profile(user):
    lock_user(user)
    return get_object_or_404(CandidateProfile.objects.select_for_update(), user=user)


def revision_tag(profile):
    return f'"profile:{profile.revision}"'


def check_revision(request, profile):
    supplied = request.headers.get("If-Match")
    if not supplied:
        raise PreconditionRequired()
    if supplied != revision_tag(profile):
        raise Conflict("This profile changed. Reload it before saving again.")


def advance(profile, *, confirmed=False):
    changed = CandidateProfile.objects.filter(pk=profile.pk, revision=profile.revision).update(
        revision=F("revision") + 1,
        profile_confirmed_at=timezone.now() if confirmed else None,
        updated_at=timezone.now(),
    )
    if not changed:
        raise Conflict("This profile changed. Reload it before saving again.")
    profile.refresh_from_db()
