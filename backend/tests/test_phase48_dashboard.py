from io import StringIO
from secrets import token_urlsafe

import pytest
from django.core.cache import cache
from django.core.management import CommandError, call_command
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.analytics.management.commands.seed_demo import DEMO_EMAIL
from apps.assessments.models import AssessmentAnswer, AssessmentAttempt
from apps.matching.models import MatchResult
from apps.resumes.models import Resume
from apps.roadmaps.models import LearningTask
from tests.test_phase41_api import ROOT, revision, signed_client
from tests.test_phase43_matching import confirmed_job, endpoint, reviewed
from tests.test_phase45_assessments import start, submit
from tests.test_phase46_roadmaps import generate, match

pytestmark = pytest.mark.django_db
DASHBOARD = ROOT + "dashboard/"


@pytest.fixture(autouse=True)
def isolate(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "private"
    cache.clear()
    yield
    cache.clear()


def test_empty_dashboard_and_isolation():
    assert APIClient().get(DASHBOARD).status_code == 401
    owner, _ = signed_client()
    empty = owner.get(DASHBOARD).json()
    assert empty["profile"] is None and empty["current_match"] is None and empty["latest_resume"] is None
    assert empty["assessment_summary"]["average_score"] is None
    assert empty["jobs"] == empty["roadmaps"] == empty["priority_gaps"] == []
    reviewed(owner)
    job, _ = confirmed_job(owner)
    submit(owner, start(owner, "docker"), 3)
    plan = generate(owner, match(owner, job))
    other, _ = signed_client("other-dashboard@example.invalid")
    assert other.get(DASHBOARD).json() == empty
    reviewed(other)
    other_summary = other.get(DASHBOARD).json()
    assert other_summary["profile"]["skill_count"] == 1
    assert other_summary["assessment_summary"]["submitted"] == 0
    assert other_summary["jobs"] == other_summary["roadmaps"] == []
    data = owner.get(DASHBOARD).json()
    assert data["jobs"][0]["score"] == 26.5625
    assert data["priority_gaps"][-1]["name"] == "Docker"
    assert data["assessment_summary"]["average_score"] == 60
    assert data["roadmaps"][0]["total"] == plan["progress"]["total"]
    assert data["skills"] == {"matched": 1, "partial": 1, "missing": 2, "demonstrated": 0}
    assert "summary" not in data["profile"]


def test_latest_per_job_current_modes_and_stale_exclusion(monkeypatch):
    owner, _ = signed_client()
    reviewed(owner)
    one, _ = confirmed_job(owner)
    two, _ = confirmed_job(owner, "Second target")
    match(owner, one)
    monkeypatch.setattr("apps.matching.services.semantic_similarity", lambda *args: (0.6, "available"))
    owner.post(endpoint(one, "match"), {}, format="json")
    match(owner, two)
    data = owner.get(DASHBOARD).json()
    assert len(data["jobs"]) == 2
    assert data["current_match"]["id"] == two["id"]
    assert len(data["recommended_matches"]) == 1
    assert data["recommended_matches"][0]["mode"] == "baseline"
    owner.patch(ROOT + "profile/", {"summary": "New summary"}, format="json", **revision(owner))
    stale = owner.get(DASHBOARD).json()
    assert all(row["stale"] for row in stale["jobs"])
    assert stale["recommended_matches"] == stale["priority_gaps"] == []
    assert stale["skills"] is None and stale["current_match"] is None


def test_demo_data_is_graded_and_idempotent(settings, monkeypatch):
    with pytest.raises(CommandError):
        call_command("seed_demo")
    settings.DEBUG = True
    settings.SETTINGS_MODULE = "config.settings.development"
    password = token_urlsafe(20)
    monkeypatch.setenv("CAREERCOMPASS_DEMO_PASSWORD", password)
    log = StringIO()
    call_command("seed_demo", stdout=log)
    call_command("seed_demo", stdout=log)
    assert password not in log.getvalue()
    user = User.objects.get(email=DEMO_EMAIL)
    assert user.check_password(password)
    assert Resume.objects.count() == AssessmentAttempt.objects.count() == 1
    assert AssessmentAnswer.objects.count() == 5 and MatchResult.objects.count() == 2
    assert LearningTask.objects.filter(status="completed").count() == 1
    client = APIClient()
    client.force_authenticate(user=user)
    data = client.get(DASHBOARD).json()
    assert data["latest_resume"]["status"] == "confirmed"
    assert data["latest_resume"]["skill_count"] > 0 and data["latest_resume"]["checks_total"] > 0
    assert data["profile"]["confirmed"] and data["profile"]["demonstrated"] == 1
    assert data["assessment_summary"]["average_score"] == 80
    assert len(data["recommended_matches"]) == 2
    assert data["roadmaps"][0]["completed"] == 1
    assert data["priority_gaps"]
    assert "storage_key" not in data["latest_resume"]
    assert "draft" not in data["latest_resume"]


def test_demo_refuses_an_existing_account(settings):
    settings.DEBUG = True
    settings.SETTINGS_MODULE = "config.settings.development"
    original = User.objects.create_user(email=DEMO_EMAIL, display_name="Existing candidate")
    with pytest.raises(CommandError):
        call_command("seed_demo")
    assert User.objects.get(email=DEMO_EMAIL).pk == original.pk
    assert not Resume.objects.exists()
