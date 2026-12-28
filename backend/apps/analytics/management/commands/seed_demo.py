"""Create a local synthetic candidate through the same services used by the API."""

import os
from getpass import getpass
from io import BytesIO
from types import SimpleNamespace
from uuid import UUID

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.accounts.serializers import RegisterSerializer
from apps.assessments.models import Assessment, AssessmentAttempt
from apps.assessments.views import public_questions, record_submission
from apps.jobs import services as jobs
from apps.jobs.models import JobRole
from apps.jobs.serializers import ConfirmRequirementsSerializer, JobSerializer
from apps.matching.services import calculate
from apps.profiles import services as profiles
from apps.profiles.models import CandidateProfile
from apps.resumes import services as resumes
from apps.resumes.serializers import ConfirmSerializer
from apps.resumes.storage import private_storage
from apps.roadmaps import services as roadmaps
from ml.evaluation.synthetic_resumes import make_docx

DEMO_ID = UUID("55bdfea9-7700-4aca-a9d3-5d4db6efaf81")
DEMO_EMAIL = "demo@example.invalid"
DEMO_RESUME = [
    "Synthetic Candidate",
    "Professional Summary",
    "I build Python services and explore data with pandas.",
    "Technical Skills",
    "Python, pandas, PostgreSQL, Git",
    "Education",
    "BSc Computing | Synthetic Institute",
    "Projects",
    "Library catalog | Built a Python script for organizing books by author.",
]
DEMO_JOBS = [
    (
        "Backend Developer",
        "Python, Django, PostgreSQL, REST API",
        "Docker, Git",
        "Build backend services and maintain database queries.",
    ),
    ("Data Analyst", "Python, SQL, pandas, Statistics", "Excel", "Analyze data and prepare dashboards."),
]
# Synthetic responses by topic, independent of the grading key or randomized option order.
RESPONSES = {
    "Collections": "set",
    "Iteration": "Index and item pairs",
    "Functions": "On each call",
    "Exceptions": "except ValueError",
    "Dictionaries": "None",
}


def validated(serializer, data):
    form = serializer(data=data)
    form.is_valid(raise_exception=True)
    return form


def import_resume(user, profile, resume):
    parsed = resumes.extract(user, resume.pk)
    draft = parsed.draft
    form = validated(
        ConfirmSerializer,
        {
            "analysis_revision": parsed.analysis_revision,
            "education": draft["education"],
            "projects": draft["projects"],
            "include_summary": True,
            "skills": [{"skill_id": row["skill_id"]} for row in draft["skills"]],
        },
    )
    request = SimpleNamespace(user=user, headers={"If-Match": profiles.revision_tag(profile)})
    profile, _, _ = resumes.confirm(request, resume.pk, form.validated_data)
    profiles.advance(profile, confirmed=True)
    return profile


def take_assessment(profile):
    bank = Assessment.objects.get(skill__slug="python", active=True, version=1)
    questions = public_questions(bank)
    attempt = AssessmentAttempt.objects.create(
        profile=profile, assessment=bank, question_order=questions, total_count=len(questions)
    )
    selections = {
        q["id"]: next(option["key"] for option in q["options"] if option["text"] == RESPONSES[q["topic"]])
        for q in questions
    }
    record_submission(profile, attempt, selections)


def create_job(user, title, required, preferred, responsibilities):
    role = JobRole.objects.get(title=title, active=True)
    body = f"Required qualifications: {required}\nPreferred qualifications: {preferred}\nResponsibilities: {responsibilities}"
    job = jobs.create(user, validated(JobSerializer, {"title": title, "role_id": role.pk, "body": body}))
    request = SimpleNamespace(user=user, headers={"If-Match": jobs.revision_tag(job)})
    job = jobs.extract(request, job.pk)
    request.headers["If-Match"] = jobs.revision_tag(job)
    form = validated(
        ConfirmRequirementsSerializer,
        {
            "requirements": [
                {"skill_id": row.skill_id, "priority": row.priority}
                for row in job.requirements.all()
                if row.priority != "unspecified"
            ],
            "min_experience_months": job.min_experience_months,
            "experience_context": job.experience_context,
            "responsibilities": job.responsibilities,
        },
    )
    return jobs.confirm(request, job.pk, form.validated_data)


class Command(BaseCommand):
    help = "Create one synthetic dashboard account in local development. Repeated runs preserve existing data."

    def handle(self, *args, **options):
        if not settings.DEBUG or settings.SETTINGS_MODULE != "config.settings.development":
            raise CommandError("Demo seeding is restricted to debug development settings.")
        existing = User.objects.filter(email=DEMO_EMAIL).first()
        if existing:
            if (
                existing.pk != DEMO_ID
                or existing.is_staff
                or existing.is_superuser
                or not existing.is_active
                or existing.deletion_pending
            ):
                raise CommandError("The demo address is unavailable.")
            self.stdout.write("Synthetic account already exists. No data changed.")
            return
        password = os.getenv("CAREERCOMPASS_DEMO_PASSWORD") or getpass("New demo password: ")
        account = validated(
            RegisterSerializer, {"email": DEMO_EMAIL, "display_name": "Synthetic Demo Candidate", "password": password}
        )
        document = BytesIO()
        make_docx(document, DEMO_RESUME)
        stored_key = None
        try:
            with transaction.atomic():
                user = User.objects.create_user(id=DEMO_ID, **account.validated_data)
                role = JobRole.objects.get(slug="backend-developer")
                profile = CandidateProfile.objects.create(
                    user=user, headline="Junior backend developer", primary_role=role, available_hours_per_week=4
                )
                profile.target_roles.add(role)
                resume = resumes.upload(user, SimpleUploadedFile("synthetic-demo.docx", document.getvalue()))
                stored_key = resume.storage_key
                profile = import_resume(user, profile, resume)
                take_assessment(profile)
                targets = [create_job(user, *job) for job in DEMO_JOBS]
                matches, _ = calculate(user, [job.pk for job in targets], "baseline", ranking=True)
                match = next(row for row in matches if row.job_id == targets[0].pk)
                plan = roadmaps.generate(user, match.job_id, match.pk)
                tasks = list(plan.tasks.all())
                roadmaps.record_status(tasks[0], "completed")
                roadmaps.record_status(tasks[1], "in_progress")
        except Exception:
            if stored_key:
                private_storage().delete(stored_key)
            raise
        self.stdout.write(f"Synthetic demo created for {DEMO_EMAIL}.")
