from math import ceil

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from apps.assessments.models import Assessment
from apps.matching.services import owned_matches, stale
from apps.profiles.services import lock_profile
from apps.skills.models import Skill
from config.api import Conflict

from .catalog import CATALOG, SESSION_MINUTES, VERSION
from .models import LearningRoadmap, LearningTask


def owned(user):
    return (
        LearningRoadmap.objects.filter(profile__user=user, status="active")
        .select_related("profile", "job", "match__job", "match__profile")
        .prefetch_related("tasks__skill")
    )


def outdated(plan):
    return plan.match is None or stale(plan.match) or plan.plan_version != VERSION


def record_status(task, status):
    if task.status == "retired":
        raise Conflict("This activity was retired when the roadmap changed.")
    if status != task.status:
        task.status = status
        task.completed_at = timezone.now() if status == "completed" else None
        task.save(update_fields=["status", "completed_at", "updated_at"])


def progress(tasks):
    active = [task for task in tasks if task.status != "retired"]
    total = len(active)
    completed = sum(task.status == "completed" for task in active)
    return {"total": total, "completed": completed, "percent": round(100 * completed / total, 1) if total else None}


def ordered_gaps(match):
    # Match snapshots already order required before preferred and weaker evidence first.
    rows = match.evidence_summary["gaps"]
    skills = {str(s.pk): s for s in Skill.objects.filter(pk__in=[r["skill_id"] for r in rows])}
    gaps = {skills[r["skill_id"]].slug: skills[r["skill_id"]] for r in rows if r["status"] != "matched"}
    seen = set()

    def visit(slug):
        if slug in seen:
            return
        seen.add(slug)
        for dependency in CATALOG.get(slug, ((),))[0]:
            if dependency in gaps:
                yield from visit(dependency)
        yield gaps[slug]

    for slug in gaps:
        yield from visit(slug)


def activities(skill):
    if skill.slug in CATALOG:
        _, topic, exercise, project = CATALOG[skill.slug]
    else:
        topic = "Foundations and terminology"
        exercise = (
            "Choose one example from the skill's official documentation and reproduce it in a practice environment."
        )
        project = "Outline a small project using this skill. Include one example input, an expected result and a check."
    yield "study", topic, f"Review {topic.lower()} in a trusted reference for {skill.name}. Note two key concepts."
    yield "exercise", "Practice exercise", exercise
    yield "project", "Mini-project", project


def schedule(plan, match):
    existing = {(task.skill_id, task.template_key): task for task in plan.tasks.all()}
    remaining = []
    for skill in ordered_gaps(match):
        for key, title, description in activities(skill):
            task = existing.pop((skill.pk, key), None)
            if task and task.status == "completed":
                continue
            if task is None:
                task = LearningTask(roadmap=plan, skill=skill, template_key=key)
            task.title = title
            task.description = description
            task.estimated_minutes = SESSION_MINUTES
            if task.status == "retired":
                task.status = "pending"
            remaining.append(task)
    for task in existing.values():
        if task.status not in ("completed", "retired"):
            task.status = "retired"
            task.save(update_fields=["status", "updated_at"])

    count = len(remaining)
    capacity = plan.hours_per_week * 60 // SESSION_MINUTES
    weeks = min(count, max(plan.preferred_weeks or 1, ceil(count / capacity)))
    if not weeks:
        return
    sessions, extra = divmod(count, weeks)
    position = 0
    for week in range(1, weeks + 1):
        size = sessions + int(week <= extra)
        for offset in range(size):
            task = remaining[position]
            position += 1
            task.week_number = week
            task.day_number = 1 + offset * 7 // size
            task.position = position
            task.save()


@transaction.atomic
def generate(user, job_id, match_id, hours_per_week=None, preferred_weeks=None):
    profile = lock_profile(user)
    match = get_object_or_404(owned_matches(user), pk=match_id, job_id=job_id, job__profile=profile)
    if stale(match):
        raise Conflict("Recalculate the job match before generating a roadmap.")
    hours = hours_per_week or profile.available_hours_per_week or 5
    plan = LearningRoadmap.objects.filter(profile=profile, job_id=job_id, status="active").first()
    if plan and (plan.match_id, plan.hours_per_week, plan.preferred_weeks, plan.plan_version) == (
        match.pk,
        hours,
        preferred_weeks,
        VERSION,
    ):
        return owned(user).get(pk=plan.pk)
    if not plan:
        plan = LearningRoadmap(profile=profile, job=match.job)
    plan.match = match
    plan.profile_revision = profile.revision
    plan.job_revision = match.job_revision
    plan.hours_per_week = hours
    plan.preferred_weeks = preferred_weeks
    plan.plan_version = VERSION
    plan.generated_at = timezone.now()
    plan.save()
    schedule(plan, match)
    return owned(user).get(pk=plan.pk)


def recommendations(plan):
    if not plan.match:
        return []
    supported = {
        str(pk)
        for pk in Assessment.objects.filter(active=True, skill__active=True, questions__isnull=False).values_list(
            "skill_id", flat=True
        )
    }
    return [
        {
            "skill_id": r["skill_id"],
            "name": r["name"],
            "priority": r["priority"],
            "reassessment": "assessment" in r["evidence_types"],
        }
        for r in plan.match.evidence_summary["gaps"]
        if r["strength"] < 1 and r["skill_id"] in supported
    ]
