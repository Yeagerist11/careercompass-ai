import hashlib
import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from apps.profiles import services as profiles
from apps.profiles.models import CandidateProfile
from apps.skills.models import CandidateSkill, Skill
from config.api import Conflict
from ml.preprocessing.documents import MAX_TEXT
from ml.preprocessing.resume import VERSION, analyze, quality, sections

from .models import ExtractionSlot, Resume, ResumeStatus
from .serializers import RECORD_SERIALIZERS
from .storage import private_storage, store, validate_upload

LEASE = timedelta(seconds=45)


class ExtractionFailed(APIException):
    status_code = 422
    default_code = "extraction_failed"


class ExtractionUnavailable(APIException):
    status_code = 503
    default_code = "extraction_unavailable"


def owns(user, pk, *, locked=False, deleting=False):
    query = Resume.objects.filter(profile__user=user)
    if not deleting:
        query = query.exclude(status=ResumeStatus.DELETING)
    if locked:
        query = query.select_for_update()
    return get_object_or_404(query, pk=pk)


def upload(user, file):
    name, suffix, media = validate_upload(file)
    key, digest = store(file, suffix)
    try:
        with transaction.atomic():
            profiles.lock_user(user)
            profile, _ = CandidateProfile.objects.get_or_create(user=user)
            if profile.resumes.count() >= 20:
                raise ValidationError({"file": ["Keep at most 20 resumes. Delete an older document first."]})
            return Resume.objects.create(
                profile=profile,
                storage_key=key,
                original_name=name,
                media_type=media,
                size_bytes=file.size,
                sha256=digest,
            )
    except Exception:
        private_storage().delete(key)
        raise


def taxonomy():
    return list(Skill.objects.filter(active=True).values("id", "slug", "name", "category", "aliases"))


def run_parser(resume):
    path = Path(private_storage().path(resume.storage_key)).resolve()
    env = {
        name: os.environ[name]
        for name in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "PATH")
        if name in os.environ
    }
    script = "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module('ml.preprocessing.worker',run_name='__main__')"
    try:
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != resume.sha256:
                return {"error_code": "integrity", "message": "Stored document failed its integrity check."}
        result = subprocess.run(
            [sys.executable, "-I", "-c", script, str(settings.BASE_DIR), str(path), resume.media_type],
            env=env,
            cwd=path.parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=False,
        )
        if result.returncode or len(result.stdout) > 1_500_000:
            return {
                "error_code": "resource_limit",
                "message": "The document exceeded parser resource limits or could not be read.",
            }
        data = json.loads(result.stdout)
        if "text" in data and (not isinstance(data["text"], str) or len(data["text"]) > MAX_TEXT):
            return {"error_code": "resource_limit", "message": "The document exceeded parser text limits."}
        return data
    except subprocess.TimeoutExpired:
        return {
            "error_code": "timeout",
            "message": "Parsing timed out. Simplify the document or enter your profile manually.",
        }
    except (OSError, ValueError):
        return {"error_code": "unavailable", "message": "The document parser is temporarily unavailable."}


def recover_expired():
    now = timezone.now()
    for slot in ExtractionSlot.objects.select_for_update().filter(expires_at__lte=now):
        if slot.resume_id:
            Resume.objects.filter(pk=slot.resume_id, status=ResumeStatus.EXTRACTING).update(
                status=ResumeStatus.FAILED,
                error_code="timeout",
                warnings=["Previous extraction expired. Retry analysis."],
            )
        slot.resume = None
        slot.expires_at = None
        slot.save()


def extract(user, pk):
    with transaction.atomic():
        profile = profiles.lock_profile(user)
        recover_expired()
        resume = owns(user, pk, locked=True)
        if profile.resumes.filter(status=ResumeStatus.EXTRACTING).exists():
            raise Conflict("An extraction is already running for your profile.")
        slot = ExtractionSlot.objects.select_for_update().filter(resume__isnull=True).order_by("pk").first()
        if not slot:
            raise ExtractionUnavailable("The parser is busy. Try again shortly.")
        now = timezone.now()
        slot.resume = resume
        slot.expires_at = now + LEASE
        slot.save()
        resume.status = ResumeStatus.EXTRACTING
        resume.last_attempt_at = now
        resume.error_code = ""
        resume.save()
    result = run_parser(resume)
    if "text" in result:
        try:
            draft = analyze(result["text"], taxonomy(), result["warnings"])
        except Exception:
            result = {"error_code": "analysis_failed", "message": "Analysis failed. Try again or use manual entry."}
    with transaction.atomic():
        profiles.lock_profile(user)
        resume = owns(user, pk, locked=True)
        if resume.last_attempt_at != now or resume.status != ResumeStatus.EXTRACTING:
            raise Conflict("This extraction is no longer current.")
        if "error_code" in result:
            resume.status = ResumeStatus.FAILED
            resume.error_code = result["error_code"]
            resume.warnings = [result["message"]]
        else:
            resume.extracted_text = result["text"]
            resume.draft = draft
            resume.warnings = draft["warnings"]
            resume.extraction_version = VERSION
            resume.status = ResumeStatus.DRAFT
            resume.analysis_revision += 1
            resume.confirmation_hash = ""
        resume.save()
        ExtractionSlot.objects.filter(pk=slot.pk, resume=resume).update(resume=None, expires_at=None)
    if "error_code" in result:
        error = (
            ExtractionUnavailable
            if result["error_code"] in {"timeout", "unavailable", "analysis_failed"}
            else ExtractionFailed
        )
        raise error(result["message"], code=result["error_code"])
    return resume


def serialize_value(value):
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder))


def check_analysis(resume, revision):
    if resume.status not in {ResumeStatus.DRAFT, ResumeStatus.CONFIRMED} or resume.analysis_revision != revision:
        raise Conflict("This analysis changed or is unavailable. Reload it before saving.")


def reviewed_skills(resume, data):
    original = {item["skill_id"]: item for item in resume.draft["skills"]}
    result = []
    for item in data:
        skill = item["skill_id"]
        result.append(
            original.get(
                str(skill.pk),
                {
                    "skill_id": str(skill.pk),
                    "name": skill.name,
                    "category": skill.category,
                    "source_excerpt": "Added during candidate review",
                    "confidence_label": "user_corrected",
                },
            )
        )
    if len({item["skill_id"] for item in result}) != len(result):
        raise ValidationError({"skills": ["Select each skill only once."]})
    return result


@transaction.atomic
def correct(user, pk, data):
    profiles.lock_profile(user)
    resume = owns(user, pk, locked=True)
    check_analysis(resume, data["analysis_revision"])
    draft = resume.draft.copy()
    for key in ("personal", "summary", *RECORD_SERIALIZERS):
        if key in data:
            draft[key] = serialize_value(data[key])
    if "skills" in data:
        draft["skills"] = reviewed_skills(resume, data["skills"])
    draft["quality"] = quality(sections(resume.extracted_text or ""), draft)
    draft["suggestions"] = [check["suggestion"] for check in draft["quality"] if not check["passed"]]
    resume.draft = draft
    resume.status = ResumeStatus.DRAFT
    resume.analysis_revision += 1
    resume.confirmation_hash = ""
    resume.save()
    return resume


def record_key(kind, data):
    fields = {
        "education": ("institution", "qualification", "field"),
        "experience": ("organization", "title", "start_date", "end_date"),
        "projects": ("title",),
        "certifications": ("name", "issuer"),
    }[kind]
    return tuple(str(data.get(field) or "").strip().casefold() for field in fields)


@transaction.atomic
def confirm(request, pk, data):
    profile = profiles.lock_profile(request.user)
    resume = owns(request.user, pk, locked=True)
    check_analysis(resume, data["analysis_revision"])
    payload = {**data, "skills": [{**item, "skill_id": str(item["skill_id"].pk)} for item in data["skills"]]}
    digest = hashlib.sha256(json.dumps(payload, cls=DjangoJSONEncoder, sort_keys=True).encode()).hexdigest()
    if resume.status == ResumeStatus.CONFIRMED and resume.confirmation_hash == digest:
        return profile, resume, 0
    profiles.check_revision(request, profile)
    if resume.status == ResumeStatus.CONFIRMED:
        raise Conflict("Save a new analysis revision before changing a confirmed import.")
    duplicates = 0
    copies = {(item["kind"], item["index"]) for item in data["copy_to_manual"]}
    for kind, serializer in RECORD_SERIALIZERS.items():
        model = serializer.Meta.model
        model.objects.filter(profile=profile, source_resume=resume).delete()
        keys = {record_key(kind, item) for item in model.objects.filter(profile=profile).values()}
        for index, item in enumerate(data[kind]):
            key = record_key(kind, item)
            if key in keys:
                duplicates += 1
                continue
            model.objects.create(profile=profile, source_resume=None if (kind, index) in copies else resume, **item)
            keys.add(key)
    CandidateSkill.objects.filter(profile=profile, resume=resume).delete()
    extracted = {item["skill_id"]: item for item in resume.draft["skills"]}
    for index, item in enumerate(data["skills"]):
        if not item["include"]:
            continue
        skill = item["skill_id"]
        CandidateSkill.objects.create(
            profile=profile,
            skill=skill,
            source_type="resume",
            resume=resume,
            confirmation_state=item["confirmation_state"],
            note=extracted.get(str(skill.pk), {}).get("source_excerpt", "")[:500],
        )
        if ("skills", index) in copies:
            CandidateSkill.objects.get_or_create(profile=profile, skill=skill, source_type="manual")
    if profile.summary_source_id == resume.pk or (data["include_summary"] and not profile.summary):
        profile.summary = resume.draft["summary"] if data["include_summary"] else ""
        profile.summary_source = resume if data["include_summary"] else None
        profile.save(update_fields=["summary", "summary_source", "updated_at"])
    elif data["include_summary"]:
        duplicates += 1
    profiles.advance(profile)
    resume.status = ResumeStatus.CONFIRMED
    resume.confirmation_hash = digest
    resume.save()
    return profile, resume, duplicates


def delete_resume(user, pk):
    with transaction.atomic():
        profile = profiles.lock_profile(user)
        recover_expired()
        resume = owns(user, pk, locked=True, deleting=True)
        if resume.status == ResumeStatus.EXTRACTING:
            raise Conflict("Wait for extraction to finish before deleting this resume.")
        if resume.status != ResumeStatus.DELETING:
            resume.status = ResumeStatus.DELETING
            resume.draft = None
            resume.extracted_text = None
            resume.save()
            if profile.summary_source_id == resume.pk:
                profile.summary = ""
                profile.summary_source = None
                profile.save(update_fields=["summary", "summary_source", "updated_at"])
            for serializer in RECORD_SERIALIZERS.values():
                serializer.Meta.model.objects.filter(source_resume=resume).delete()
            CandidateSkill.objects.filter(resume=resume).delete()
            profile.matches.all().delete()
            profiles.advance(profile)
    return finish_resume_delete(resume)


def finish_resume_delete(resume):
    try:
        private_storage().delete(resume.storage_key)
    except OSError:
        return False
    Resume.objects.filter(pk=resume.pk, status=ResumeStatus.DELETING).delete()
    return True


def finish_account_delete(user_id):
    user = get_user_model().objects.filter(pk=user_id, deletion_pending=True).first()
    if not user:
        return True
    for resume in Resume.objects.filter(profile__user=user):
        try:
            private_storage().delete(resume.storage_key)
        except OSError:
            return False
    with transaction.atomic():
        get_user_model().objects.select_for_update().filter(pk=user_id, deletion_pending=True).delete()
    return True
