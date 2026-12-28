from collections import Counter

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.roadmaps.models import LearningTask
from apps.skills.models import CandidateSkill
from tests.test_phase41_api import ROOT, revision, signed_client
from tests.test_phase43_matching import confirmed_job, endpoint, reviewed
from tests.test_phase45_assessments import start, submit

pytestmark = pytest.mark.django_db
URL = ROOT + "roadmaps/"


@pytest.fixture(autouse=True)
def clear_throttles():
    cache.clear()
    yield
    cache.clear()


def match(owner, job):
    response = owner.post(endpoint(job, "match"), {"mode": "baseline"}, format="json")
    assert response.status_code == 200, response.content
    return {"job_id": job["id"], "match_id": response.json()["id"]}


def generate(owner, payload, **options):
    response = owner.post(URL + "generate/", {**payload, **options}, format="json")
    assert response.status_code == 200, response.content
    return response.json()


def detail(plan):
    return f"{URL}{plan['id']}/"


def task_url(plan, task):
    return f"{detail(plan)}tasks/{task['id']}/"


def test_deterministic_prerequisites_and_schedule():
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(
        owner,
        body="Required qualifications: Django, PostgreSQL, SQL, JavaScript, React. Preferred qualifications: Docker.",
    )
    data = match(owner, job)
    plan = generate(owner, data, hours_per_week=1, preferred_weeks=2)
    tasks = plan["tasks"]
    names = [t["skill_name"] for t in tasks]
    assert names.index("SQL") < names.index("PostgreSQL")
    assert names.index("JavaScript") < names.index("React")
    assert names[-1] == "Docker"
    assert "Python" not in names
    assert [t["template_key"] for t in tasks[:3]] == ["study", "exercise", "project"]
    assert all(1 <= t["day_number"] <= 7 for t in tasks)
    assert max(Counter(t["week_number"] for t in tasks).values()) <= 2
    assert plan["estimated_weeks"] == 9
    assert generate(owner, data, hours_per_week=1, preferred_weeks=2) == plan
    longer = generate(owner, data, hours_per_week=5, preferred_weeks=12)
    assert longer["estimated_weeks"] == 12
    assert [t["id"] for t in longer["tasks"]] == [t["id"] for t in tasks]
    assert owner.get(URL, {"job_id": job["id"]}).json()["results"] == [longer]


def test_progress_persists_without_skill_verification():
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(owner)
    plan = generate(owner, match(owner, job))
    assert plan["hours_per_week"] == 5
    url = task_url(plan, plan["tasks"][0])
    evidence = list(CandidateSkill.objects.values())
    assert owner.patch(url, {"status": "in_progress"}, format="json").json()["task"]["status"] == "in_progress"
    completed = owner.patch(url, {"status": "completed"}, format="json").json()
    assert completed["task"]["completed_at"]
    assert owner.patch(url, {"completed": True}, format="json").json() == completed
    assert owner.get(detail(plan)).json()["progress"] == completed["progress"]
    assert owner.get(detail(plan) + "progress/").json() == {"total": 9, "completed": 1, "percent": 11.1, "stale": False}
    assert list(CandidateSkill.objects.values()) == evidence
    assert owner.patch(url, {"status": "pending"}, format="json").json()["task"]["completed_at"] is None
    for invalid in [{"status": "retired"}, {"completed_at": "today"}, {"status": "completed", "completed": True}, {}]:
        assert owner.patch(url, invalid, format="json").status_code == 400


def test_assessment_replan_preserves_history_and_retires_obsolete_work():
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(
        owner, body="Required qualifications: Docker. Preferred qualifications: Python. Build a web application."
    )
    submit(owner, start(owner, "docker"), 3)
    data = match(owner, job)
    plan = generate(owner, data)
    assert plan["gaps"][0]["status"] == "partial"
    assert plan["recommendations"][0]["reassessment"]
    first, second, _ = plan["tasks"]
    completed = owner.patch(task_url(plan, first), {"status": "completed"}, format="json").json()["task"]
    submit(owner, start(owner, "docker"), 5)
    assert owner.get(detail(plan)).json()["stale"]
    assert owner.post(URL + "generate/", data, format="json").status_code == 409
    updated = generate(owner, match(owner, job))
    assert updated["id"] == plan["id"]
    assert updated["tasks"] == [completed]
    assert updated["progress"]["percent"] == 100
    assert updated["gaps"] == []
    assert [r["name"] for r in updated["recommendations"]] == ["Python"]
    assert owner.patch(task_url(plan, second), {"status": "completed"}, format="json").status_code == 409
    assert LearningTask.objects.filter(status="retired").count() == 2


def test_empty_plan_and_ownership():
    assert APIClient().get(URL).status_code == 401
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(owner, body="Required qualifications: Python. Develop a small backend service.")
    data = match(owner, job)
    empty = generate(owner, data)
    assert empty["progress"] == {"total": 0, "completed": 0, "percent": None}
    assert not empty["tasks"]
    other_job, _ = confirmed_job(owner, "Second job")
    plan = generate(owner, match(owner, other_job))
    task = plan["tasks"][0]
    assert owner.patch(task_url(empty, task), {"completed": True}, format="json").status_code == 404
    assert owner.post(URL + "generate/", {**data, "job_id": other_job["id"]}, format="json").status_code == 404
    for invalid in [
        {"hours_per_week": 0},
        {"hours_per_week": 41},
        {"preferred_weeks": 53},
        {"preferred_weeks": 0},
        {"tasks": []},
    ]:
        assert owner.post(URL + "generate/", {**data, **invalid}, format="json").status_code == 400
    other, _ = signed_client("other-roadmap@example.invalid")
    reviewed(other)
    assert other.get(URL).json()["count"] == 0
    assert other.get(detail(plan)).status_code == 404
    assert other.get(detail(plan) + "progress/").status_code == 404
    assert other.patch(task_url(plan, task), {"status": "completed"}, format="json").status_code == 404
    assert other.post(URL + "generate/", data, format="json").status_code == 404


def test_profile_availability_and_general_practice_fallback():
    owner, _ = signed_client()
    reviewed(owner)
    assert (
        owner.patch(ROOT + "profile/", {"available_hours_per_week": 2}, format="json", **revision(owner)).status_code
        == 200
    )
    assert (
        owner.post(ROOT + "profile/confirm/", {"experience_known": False}, format="json", **revision(owner)).status_code
        == 200
    )
    job, _ = confirmed_job(owner, body="Required qualifications: Java. Build a small backend service.")
    plan = generate(owner, match(owner, job))
    assert plan["hours_per_week"] == 2
    assert len(plan["tasks"]) == 3
    assert not any(t["curated"] for t in plan["tasks"])
    assert plan["recommendations"] == []
