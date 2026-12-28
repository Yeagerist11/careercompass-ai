import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.assessments.models import AssessmentAnswer, AssessmentAttempt
from apps.matching.models import MatchResult
from apps.profiles.models import CandidateProfile
from apps.roadmaps.models import LearningRoadmap, LearningTask
from apps.skills.models import CandidateSkill
from tests.test_phase41_api import ROOT, signed_client
from tests.test_phase43_matching import confirmed_job, endpoint, reviewed, skill_id
from tests.test_phase45_assessments import start, submit

pytestmark = pytest.mark.django_db
URL = ROOT + "simulator/"


@pytest.fixture(autouse=True)
def clear_throttles():
    cache.clear()
    yield
    cache.clear()


def scenario(owner, jobs, skills=(), **options):
    payload = {
        "job_ids": [job["id"] for job in jobs],
        "hypothetical_skill_ids": [skill_id(s) for s in skills],
        "mode": "baseline",
        **options,
    }
    response = owner.post(URL, payload, format="json")
    assert response.status_code == 200, response.content
    return response.json()


def database_state():
    return [
        list(model.objects.values())
        for model in (
            CandidateProfile,
            CandidateSkill,
            AssessmentAttempt,
            AssessmentAnswer,
            MatchResult,
            LearningRoadmap,
            LearningTask,
        )
    ]


def test_combined_improvements_match_preview_with_no_database_writes():
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(owner)
    match = owner.post(endpoint(job, "match"), {"mode": "baseline"}, format="json").json()
    preview = owner.post(
        f"{ROOT}matches/{match['id']}/gaps/preview/",
        {"skill_ids": [skill_id("django"), skill_id("docker")]},
        format="json",
    ).json()
    before = database_state()
    row = scenario(owner, [job], ["django", "docker"])["results"][0]
    assert row["before"]["score"] == 17.1875
    assert row["after"]["score"] == 48.4375
    assert row["delta"] == 31.25
    assert row["after"]["factors"] == preview["factors"]
    assert {gap["name"] for gap in row["after"]["gaps"] if gap["status"] != "matched"} == {"PostgreSQL"}
    assert all("hypothetical" not in gap["evidence_types"] for gap in row["before"]["gaps"])
    assert row["after"]["score"] == pytest.approx(sum(f["contribution"] for f in row["after"]["factors"]))
    assert database_state() == before


def test_assessment_scenario_keeps_actual_partial_and_claim_evidence():
    owner, _ = signed_client()
    reviewed(owner)
    submit(owner, start(owner, "docker"), 3)
    job, _ = confirmed_job(owner)
    before = database_state()
    initial = scenario(owner, [job])
    assert initial["results"][0]["delta"] == 0
    assert set(initial["assessment_skill_ids"]) == {skill_id("python"), skill_id("docker")}
    row = scenario(owner, [job], ["python", "docker"], demonstrated_skill_ids=[skill_id("python"), skill_id("docker")])[
        "results"
    ][0]
    assert row["before"]["score"] == 26.5625
    assert row["after"]["score"] == pytest.approx(41.6667)
    assert {gap["name"]: gap["strength"] for gap in row["after"]["gaps"]} == {
        "Python": 1,
        "Docker": 1,
        "Django": 0,
        "PostgreSQL": 0,
    }
    assert database_state() == before


def test_comparison_is_job_specific_and_keeps_common_mode(monkeypatch):
    owner, _ = signed_client()
    reviewed(owner)
    first, _ = confirmed_job(owner)
    second, _ = confirmed_job(
        owner,
        "Data role",
        body="Required: SQL, Python. Preferred: Git. Responsibilities: Analyze data and write reports.",
    )
    monkeypatch.setattr("apps.matching.services.semantic_similarity", lambda *args: (0.6, "available"))
    result = scenario(owner, [first, second], ["docker"], mode="auto")
    assert result["mode"] == "semantic"
    for item in result["results"]:
        before = item["before"]["factors"]
        after = item["after"]["factors"]
        assert before[2:] == after[2:]
        assert before[2]["value"] == 0.6
        assert before[2]["active_weight"] == after[2]["active_weight"]
        if item["job_id"] == second["id"]:
            assert item["delta"] == 0 and item["hypothetical_skills"] == []
        else:
            assert item["delta"] > 0 and item["hypothetical_skills"] == [skill_id("docker")]
    values = iter([(0.6, "available"), (None, "model_runtime_unavailable")])
    monkeypatch.setattr("apps.matching.services.semantic_similarity", lambda *args: next(values))
    fallback = scenario(owner, [first, second], ["sql"], mode="auto")
    assert fallback["limitations"] and fallback["mode"] == "baseline"
    assert all(row["mode"] == "baseline" for row in fallback["results"])
    assert not MatchResult.objects.exists()


def test_validation_and_ownership():
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(owner)
    payload = {"job_ids": [job["id"]], "hypothetical_skill_ids": [skill_id("docker")], "mode": "baseline"}
    assert APIClient().post(URL, payload, format="json").status_code == 401
    other, _ = signed_client("other-simulation@example.invalid")
    reviewed(other)
    assert other.post(URL, payload, format="json").status_code == 404
    for invalid in [
        {"job_ids": []},
        {"job_ids": [job["id"]] * 2},
        {"job_ids": [job["id"]] * 6},
        {"hypothetical_skill_ids": [skill_id("docker")] * 2},
        {"hypothetical_skill_ids": [skill_id("git")]},
        {"hypothetical_skill_ids": [skill_id("python")]},
        {"demonstrated_skill_ids": [skill_id("python")]},
        {"hypothetical_skill_ids": [skill_id("django")], "demonstrated_skill_ids": [skill_id("django")]},
        {"score": 100},
        {"job_revisions": {}},
        {"mode": "arbitrary"},
    ]:
        assert owner.post(URL, {**payload, **invalid}, format="json").status_code == 400
    assert not MatchResult.objects.exists()


def test_revision_preconditions_and_concurrent_change(monkeypatch):
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(owner)
    row = scenario(owner, [job])["results"][0]
    payload = {
        "job_ids": [job["id"]],
        "hypothetical_skill_ids": [skill_id("docker")],
        "profile_revision": row["profile_revision"],
        "job_revisions": {job["id"]: row["job_revision"]},
    }
    assert (
        owner.post(URL, {**payload, "job_revisions": {job["id"]: row["job_revision"] + 1}}, format="json").status_code
        == 409
    )
    submit(owner, start(owner, "docker"), 3)
    assert owner.post(URL, payload, format="json").status_code == 409

    def change(*args):
        CandidateProfile.objects.update(revision=row["profile_revision"] + 2)
        return 0.6, "available"

    monkeypatch.setattr("apps.matching.services.semantic_similarity", change)
    assert owner.post(URL, {"job_ids": [job["id"]], "hypothetical_skill_ids": []}, format="json").status_code == 409
    assert not MatchResult.objects.exists()
