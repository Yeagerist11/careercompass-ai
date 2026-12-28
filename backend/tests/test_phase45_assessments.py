from datetime import timedelta

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.assessments.models import Assessment, AssessmentAnswer, AssessmentAttempt, Question
from apps.skills.models import CandidateSkill
from tests.test_phase41_api import ROOT, signed_client
from tests.test_phase43_matching import confirmed_job, endpoint, reviewed, skill_id

pytestmark = pytest.mark.django_db
CATALOG = ROOT + "assessments/"
HISTORY = ROOT + "assessment-attempts/"


@pytest.fixture(autouse=True)
def clear_throttles():
    cache.clear()
    yield
    cache.clear()


def start(client, slug="python"):
    assessment = Assessment.objects.get(skill__slug=slug)
    response = client.post(f"{CATALOG}{assessment.pk}/start/", {}, format="json")
    assert response.status_code == 201, response.content
    return response.json()


def selections(attempt, correct=5):
    answers = []
    for index, row in enumerate(attempt["questions"]):
        key = Question.objects.get(pk=row["id"]).correct_option_key
        if index >= correct:
            key = next(o["key"] for o in row["options"] if o["key"] != key)
        answers.append({"question_id": row["id"], "option_key": key})
    return {"answers": answers}


def submit(owner, attempt, count):
    response = owner.post(f"{HISTORY}{attempt['id']}/submit/", selections(attempt, count), format="json")
    assert response.status_code == 200, response.content
    return response.json()


def test_catalog_and_private_attempts():
    assert APIClient().get(CATALOG).status_code == 401
    owner, _ = signed_client()
    reviewed(owner)
    call_command("seed_assessments")
    catalog = owner.get(CATALOG).json()["results"]
    assert len(catalog) == 6 and Question.objects.count() == 30
    assert {a["skill_id"] for a in catalog} == {
        skill_id(slug) for slug in ["python", "sql", "machine-learning", "git", "docker", "rest-api"]
    }
    assert not owner.get(CATALOG, {"skill_id": skill_id("django")}).json()["results"]
    attempt = start(owner)
    url = f"{HISTORY}{attempt['id']}/"
    again = owner.post(f"{CATALOG}{attempt['assessment_id']}/start/", {}, format="json")
    assert again.status_code == 200 and again.json() == attempt
    for response in (again, owner.get(url), owner.get(HISTORY)):
        assert b"correct_option_key" not in response.content and b"explanation" not in response.content
    assert owner.get(url + "result/").status_code == 409
    other, _ = signed_client("other-assessment@example.invalid")
    reviewed(other)
    assert other.get(HISTORY).json()["count"] == 0
    for suffix in ["", "result/"]:
        assert other.get(url + suffix).status_code == 404
    assert other.post(url + "submit/", selections(attempt), format="json").status_code == 404
    submit(owner, attempt, 5)
    assert other.get(url + "result/").status_code == 404


def test_strict_submission_and_idempotent_retries():
    owner, _ = signed_client()
    reviewed(owner)
    attempt = start(owner)
    url = f"{HISTORY}{attempt['id']}/"
    payload = selections(attempt, 4)
    rows = payload["answers"]
    for invalid in [
        {"answers": rows[:-1]},
        {"answers": rows[:-1] + [rows[0]]},
        {"answers": [{**rows[0], "option_key": "X"}, *rows[1:]]},
        {
            "answers": [
                {**rows[0], "question_id": str(Question.objects.filter(assessment__skill__slug="git").first().pk)},
                *rows[1:],
            ]
        },
        {**payload, "score": 100},
        {"answers": [{**rows[0], "is_correct": True}, *rows[1:]]},
    ]:
        assert owner.post(url + "submit/", invalid, format="json").status_code == 400
    assert not AssessmentAnswer.objects.exists()
    result = submit(owner, attempt, 4)
    assert result["score"] == 80 and result["passed"] and result["strength"] == 1
    assert len(result["topic_results"]) == 5
    assert all(row["explanation"] and row["correct_option_key"] for row in result["questions"])
    assert owner.get(url + "result/").json() == result
    assert owner.post(url + "submit/", {"answers": rows[::-1]}, format="json").json() == result
    assert owner.post(url + "submit/", selections(attempt, 5), format="json").status_code == 409
    assert AssessmentAnswer.objects.count() == 5
    assert CandidateSkill.objects.filter(source_type="assessment").count() == 1


def test_evidence_changes_gaps_stales_matches_and_preserves_best_score():
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(owner)

    def match():
        response = owner.post(endpoint(job, "match"), {"mode": "baseline"}, format="json")
        assert response.status_code == 200, response.content
        return response.json()

    before = match()
    url = f"{ROOT}matches/{before['id']}/gaps/"
    failed = submit(owner, start(owner, "docker"), 2)
    assert failed["strength"] == 0 and failed["evidence"] is None
    assert not owner.get(url).json()["stale"]
    partial = submit(owner, start(owner, "docker"), 3)
    assert partial["strength"] == 0.5 and not partial["passed"]
    assert owner.get(url).json()["stale"]
    updated = match()
    assert updated["score"] == pytest.approx(26.5625)
    assert next(row for row in updated["gaps"] if row["name"] == "Docker")["status"] == "partial"
    submit(owner, start(owner, "docker"), 5)
    submit(owner, start(owner, "docker"), 1)
    after = match()
    assert after["score"] == pytest.approx(35.9375)
    assert next(row for row in after["gaps"] if row["name"] == "Docker")["evidence_types"] == ["assessment"]
    common = owner.get(ROOT + "matches/gaps/common/").json()["results"]
    assert "Docker" not in {r["name"] for r in common}
    profile = owner.get(ROOT + "profile/").json()
    assert profile["profile_confirmed_at"]
    evidence = next(row for row in profile["skills"] if row["skill"]["slug"] == "docker")
    assert evidence["assessment_score"] == 100 and evidence["strength"] == 1
    assert len(evidence["evidence"]) == 2


def test_configured_thresholds_and_manual_evidence():
    owner, _ = signed_client()
    reviewed(owner)
    Assessment.objects.filter(skill__slug="python").update(pass_threshold=90, partial_threshold=60)
    result = submit(owner, start(owner), 4)
    assert not result["passed"] and result["strength"] == 0.5
    summary = owner.get(ROOT + "profile/").json()["skills"][0]
    assert summary["strength"] == 0.75 and summary["assessment_score"] == 80
    assert {entry["source_type"] for entry in summary["evidence"]} == {"manual", "assessment"}


def test_expiry_blocks_grading_and_allows_new_attempt():
    owner, _ = signed_client()
    reviewed(owner)
    Assessment.objects.filter(skill__slug="python").update(duration_minutes=1)
    attempt = start(owner)
    AssessmentAttempt.objects.filter(pk=attempt["id"]).update(created_at=timezone.now() - timedelta(minutes=2))
    url = f"{HISTORY}{attempt['id']}/"
    assert owner.get(url).json()["status"] == "expired"
    assert owner.post(url + "submit/", selections(attempt), format="json").status_code == 409
    assert start(owner)["id"] != attempt["id"]
    assert AssessmentAttempt.objects.get(pk=attempt["id"]).status == "expired"
    assert not AssessmentAnswer.objects.exists()


def test_profile_deletion_removes_private_results_and_keeps_catalog():
    owner, _ = signed_client()
    reviewed(owner)
    submit(owner, start(owner), 5)
    AssessmentAttempt.objects.get().profile.delete()
    assert not AssessmentAnswer.objects.exists()
    assert not AssessmentAttempt.objects.exists()
    assert not CandidateSkill.objects.exists()
    assert Question.objects.count() == 30
