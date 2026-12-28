import json
from datetime import date
from decimal import Decimal

import pytest
from django.core.cache import cache

from apps.jobs.services import taxonomy
from apps.matching.models import MatchResult
from apps.matching.services import candidate_representation
from apps.profiles.models import CandidateProfile, WorkExperience
from apps.skills.models import CandidateSkill, Skill
from ml.embeddings.encoder import cosine_similarity, load_encoder, semantic_similarity
from ml.matching.representation import (
    Candidate,
    Evidence,
    Job,
    Requirement,
    Work,
    experience_alignment,
    safe_projection,
)
from ml.preprocessing.jobs import analyze_job
from ml.scoring.engine import score_match
from tests.test_phase41_api import ROOT, create_profile, revision, signed_client

pytestmark = pytest.mark.django_db
MONTH = date(2026, 12, 1)
BODY = "Job title: Backend Developer\nRequired qualifications: Python, Django, Postgres\nPreferred qualifications: Docker\nExperience: 6 months of backend development experience\nResponsibilities: Build backend services and optimize database queries."


@pytest.fixture(autouse=True)
def throttles():
    cache.clear()
    yield
    cache.clear()


def skill_id(slug):
    return str(Skill.objects.get(slug=slug).pk)


def reviewed(owner):
    create_profile(owner)
    response = owner.post(
        ROOT + "profile/skills/",
        {"skill_id": skill_id("python"), "proficiency": "advanced"},
        format="json",
        **revision(owner),
    )
    assert response.status_code == 201, response.content
    response = owner.post(ROOT + "profile/confirm/", {"experience_known": False}, format="json", **revision(owner))
    assert response.status_code == 200, response.content


def create_job(owner, title="Backend Developer", body=BODY):
    response = owner.post(
        ROOT + "jobs/",
        {
            "title": title,
            "company": "Synthetic Company",
            "body": body,
            "employment_type": "full_time",
            "location": "Synthetic City",
            "workplace": "remote",
        },
        format="json",
    )
    assert response.status_code == 201, response.content
    return response.json(), {"HTTP_IF_MATCH": response["ETag"]}


def endpoint(job, action=""):
    return ROOT + f"jobs/{job['id']}/" + (f"{action}/" if action else "")


def confirm_payload(job):
    return {
        "requirements": [
            {"skill_id": item["skill_id"], "priority": item["priority"]}
            for item in job["requirements"]
            if item["priority"] != "unspecified"
        ],
        "min_experience_months": job["min_experience_months"],
        "experience_context": job["experience_context"],
        "responsibilities": job["responsibilities"],
        "education": job["education"],
        "certifications": job["certifications"],
    }


def confirmed_job(owner, title="Backend Developer", body=BODY):
    job, tag = create_job(owner, title, body)
    result = owner.post(endpoint(job, "extract"), {}, format="json", **tag)
    assert result.status_code == 200, result.content
    job = result.json()
    result = owner.put(endpoint(job, "requirements"), confirm_payload(job), format="json", HTTP_IF_MATCH=result["ETag"])
    assert result.status_code == 200, result.content
    return result.json(), {"HTTP_IF_MATCH": result["ETag"]}


def test_job_crud_extraction_review_and_revision():
    owner, _ = signed_client()
    job, tag = create_job(owner)
    assert owner.get(ROOT + "jobs/").json()["count"] == 1
    assert owner.post(endpoint(job, "extract"), {}, format="json").status_code == 428
    response = owner.post(endpoint(job, "extract"), {}, format="json", **tag)
    assert response.status_code == 200, response.content
    job = response.json()
    assert job["min_experience_months"] == 6 and job["extracted_title"] == "Backend Developer"
    assert {row["skill"]["slug"] for row in job["requirements"] if row["priority"] == "required"} == {
        "python",
        "django",
        "postgresql",
    }
    assert {row["skill"]["slug"] for row in job["requirements"] if row["priority"] == "preferred"} == {"docker"}
    payload = confirm_payload(job)
    payload["requirements"].append(payload["requirements"][0])
    assert (
        owner.put(endpoint(job, "requirements"), payload, format="json", HTTP_IF_MATCH=response["ETag"]).status_code
        == 400
    )
    assert owner.put(endpoint(job, "requirements"), confirm_payload(job), format="json", **tag).status_code == 409
    confirmed = owner.put(
        endpoint(job, "requirements"), confirm_payload(job), format="json", HTTP_IF_MATCH=response["ETag"]
    )
    assert confirmed.status_code == 200 and confirmed.json()["requirements_state"] == "confirmed"
    change = owner.patch(
        endpoint(job),
        {"body": "Required: Python. Responsibilities: Build backend services."},
        format="json",
        HTTP_IF_MATCH=confirmed["ETag"],
    )
    assert change.json()["requirements_state"] == "draft" and change.json()["requirements"] == []
    assert owner.delete(endpoint(job), HTTP_IF_MATCH=change["ETag"]).status_code == 204
    assert owner.get(endpoint(job)).status_code == 404


def test_requirement_aliases_priority_negation_and_overlaps():
    result = analyze_job(
        "Required qualifications: React Native, JavaScript, SQL Server, JS, DRF, sklearn\nPreferred qualifications: ReactJS, K8s, Postgres, ML\nResponsibilities: GraphQL is mentioned. Go to market and R&D. Java is not required.\nExperience: 2-4 years of backend development experience\nEducation: Bachelor degree\nCertifications: Relevant certificate",
        taxonomy(),
    )
    skills = {str(item["id"]): item["slug"] for item in taxonomy()}
    pairs = {skills[item["skill_id"]]: item["priority"] for item in result["requirements"]}
    assert pairs == {
        "react-native": "required",
        "javascript": "required",
        "sql-server": "required",
        "drf": "required",
        "scikit-learn": "required",
        "react": "preferred",
        "kubernetes": "preferred",
        "postgresql": "preferred",
        "machine-learning": "preferred",
        "graphql": "unspecified",
    }
    assert result["min_experience_months"] == 24
    assert "Bachelor" in result["education"] and "certificate" in result["certifications"]


def test_approved_baseline_example_missing_required_and_deduplicated_evidence():
    candidate = Candidate(
        evidence=(
            Evidence("python", 0.75, ("manual",)),
            Evidence("python", 0.5, ("resume_draft",)),
            Evidence("postgres", 0.5, ("resume_draft",)),
        )
    )
    job = Job(
        (
            Requirement("python", "Python", "required"),
            Requirement("django", "Django", "required"),
            Requirement("postgres", "PostgreSQL", "required"),
            Requirement("docker", "Docker", "preferred"),
            Requirement("python", "Python", "preferred"),
        ),
        6,
        "Backend Developer",
    )
    result = score_match(candidate, job, MONTH, [])
    assert result["score"] == Decimal("28.6458") and result["mode"] == "baseline"
    assert (
        len(result["gaps"]) == 4
        and next(item for item in result["gaps"] if item["name"] == "Django")["status"] == "missing"
    )
    assert next(item for item in result["gaps"] if item["name"] == "PostgreSQL")["status"] == "partial"
    assert sum(factor["contribution"] for factor in result["factors"]) == pytest.approx(
        float(result["score"]), abs=0.0001
    )
    assert sum(factor["active_weight"] for factor in result["factors"]) == pytest.approx(1)


def test_experience_overlap_current_month_and_unknown():
    candidate = Candidate(
        work=(
            Work("Backend Developer", "Build backend services", date(2025, 1, 1), date(2025, 6, 30)),
            Work("Backend Engineer", "Build backend services", date(2025, 4, 1), date(2025, 12, 31)),
            Work("Business Analyst", "Gather requirements", date(2020, 1, 1), date(2021, 12, 31)),
            Work("Backend Developer", "Build services", date(2026, 11, 1), None, True),
        ),
        experience_known=True,
    )
    job = Job((Requirement("x", "X", "required"),), 24, "Backend Developer")
    result = experience_alignment(candidate, job, MONTH, [])
    assert result["known_months"] == 13 and result["value"] == pytest.approx(13 / 24)
    assert experience_alignment(Candidate(), job, MONTH, [])["reason"] == "experience_unknown"
    assert (
        experience_alignment(Candidate(experience_known=True), job, MONTH, [])["reason"]
        == "known_zero_relevant_experience"
    )
    incomplete = Candidate(work=(Work("Backend Developer", "Build services", None, None),), experience_known=True)
    assert experience_alignment(incomplete, job, MONTH, [])["reason"] == "experience_incomplete"


@pytest.mark.parametrize("strength", [-0.1, 1.1, float("nan")])
def test_invalid_strength_rejected(strength):
    with pytest.raises(ValueError):
        score_match(
            Candidate(evidence=(Evidence("x", strength, ()),)), Job((Requirement("x", "X", "required"),)), MONTH, []
        )


def test_missing_factors_empty_requirements_and_bounds():
    candidate = Candidate(evidence=(Evidence("x", 0.75, ("manual",)),))
    job = Job((Requirement("x", "X", "required"),))
    baseline = score_match(candidate, job, MONTH, [])
    assert baseline["score"] == Decimal("75.0000")
    assert len([item for item in baseline["factors"] if item["value"] is None]) == 3
    semantic = score_match(candidate, job, MONTH, [], 0.6, "available")
    assert semantic["mode"] == "semantic" and 0 <= semantic["score"] <= 100
    assert score_match(candidate, job, MONTH, [], float("nan"), "available")["mode"] == "baseline"
    with pytest.raises(ValueError):
        score_match(candidate, Job(()), MONTH, [])
    with pytest.raises(ValueError):
        score_match(
            candidate,
            job,
            MONTH,
            [],
            config={"version": "x", "weights": {"required": 55, "preferred": 15, "semantic": 20, "experience": 20}},
        )


def test_cosine_and_actual_embedding_if_provisioned():
    assert cosine_similarity((1, 0), (1, 0)) == 1
    assert cosine_similarity((1, 0), (-1, 0)) == 0
    with pytest.raises(ValueError):
        cosine_similarity((0, 0), (1, 0))
    model, reason = load_encoder()
    if model is None:
        pytest.skip(f"Optional local model unavailable: {reason}")
    value, reason = semantic_similarity(
        ("build predictive models", "clean datasets"), ("train predictive models", "evaluate model metrics")
    )
    assert reason == "available" and value is not None and 0 <= value <= 1


def test_api_match_snapshot_explanation_and_staleness(monkeypatch):
    owner, _ = signed_client()
    reviewed(owner)
    job, tag = confirmed_job(owner)
    monkeypatch.setattr("apps.matching.services.semantic_similarity", lambda *args: (None, "model_runtime_unavailable"))
    response = owner.post(endpoint(job, "match"), {"mode": "auto"}, format="json")
    assert response.status_code == 200, response.content
    result = response.json()
    assert result["mode"] == "baseline" and result["semantic_reason"] == "model_runtime_unavailable"
    assert result["score"] == pytest.approx(17.1875)
    report = owner.get(ROOT + f"matches/{result['id']}/explanation/").json()
    assert report["factors"] == result["factors"] and report["gaps"] == result["gaps"] and not report["stale"]
    assert owner.post(endpoint(job, "match"), {"mode": "auto"}, format="json").json()["id"] == result["id"]
    owner.patch(endpoint(job), {"company": "Changed Synthetic Company"}, format="json", **tag)
    assert owner.get(ROOT + f"matches/{result['id']}/").json()["stale"]
    assert owner.get(ROOT + "matches/?current_only=true").json()["count"] == 0
    updated = owner.post(endpoint(job, "match"), {"mode": "baseline"}, format="json").json()
    assert updated["id"] != result["id"] and not updated["stale"]
    owner.patch(ROOT + "profile/", {"summary": "Changed reviewed career summary"}, format="json", **revision(owner))
    assert owner.get(ROOT + f"matches/{updated['id']}/").json()["stale"]
    assert owner.post(endpoint(job, "match"), {}, format="json").status_code == 422


def test_resume_deletion_purges_match_snapshots(settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from ml.evaluation.synthetic_resumes import make_docx

    settings.MEDIA_ROOT = tmp_path / "private"
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(owner)
    path = tmp_path / "synthetic.docx"
    make_docx(path, ["Skills", "Python"])
    upload = owner.post(
        ROOT + "resumes/", {"file": SimpleUploadedFile(path.name, path.read_bytes())}, format="multipart"
    )
    assert upload.status_code == 201, upload.content
    result = owner.post(endpoint(job, "match"), {"mode": "baseline"}, format="json").json()
    assert MatchResult.objects.filter(pk=result["id"]).exists()
    assert owner.delete(ROOT + f"resumes/{upload.json()['id']}/").status_code == 204
    assert not MatchResult.objects.filter(pk=result["id"]).exists()
    assert owner.get(ROOT + f"matches/{result['id']}/").status_code == 404


def test_unconfirmed_profile_job_and_empty_requirements():
    owner, _ = signed_client()
    job, tag = create_job(owner)
    assert owner.post(endpoint(job, "match"), {}, format="json").status_code == 422
    owner.post(ROOT + "profile/skills/", {"skill_id": skill_id("python")}, format="json", **revision(owner))
    owner.post(ROOT + "profile/confirm/", {"experience_known": True}, format="json", **revision(owner))
    assert owner.post(endpoint(job, "match"), {}, format="json").status_code == 422
    response = owner.put(
        endpoint(job, "requirements"),
        {"requirements": [], "min_experience_months": None, "experience_context": "", "responsibilities": ""},
        format="json",
        **tag,
    )
    assert response.status_code == 400 and MatchResult.objects.count() == 0


def test_hybrid_and_consistent_ranking_fallback(monkeypatch):
    owner, _ = signed_client()
    reviewed(owner)
    first, _ = confirmed_job(owner, "A Backend")
    second, _ = confirmed_job(
        owner,
        "B Backend",
        "Required: Python, Django, Postgres\nPreferred: Docker\nExperience: 6 months of backend development experience",
    )
    monkeypatch.setattr(
        "apps.matching.services.semantic_similarity",
        lambda left, right: (0.6, "available") if right else (None, "safe_projection_empty"),
    )
    response = owner.post(endpoint(first, "match"), {}, format="json")
    assert response.status_code == 200 and response.json()["mode"] == "semantic"
    assert (
        response.json()["model_revision"]
        and next(factor for factor in response.json()["factors"] if factor["key"] == "semantic")["value"] == 0.6
    )
    ranked = owner.post(ROOT + "matches/rank/", {"job_ids": [second["id"], first["id"]]}, format="json")
    assert ranked.status_code == 200, ranked.content
    assert ranked.json()["mode"] == "baseline" and ranked.json()["limitations"]
    assert [item["job_title"] for item in ranked.json()["results"]] == ["A Backend", "B Backend"]
    assert all(item["mode"] == "baseline" for item in ranked.json()["results"])
    assert all(item["semantic_reason"] == "ranking_common_baseline" for item in ranked.json()["results"])


def test_private_job_and_match_access():
    owner, _ = signed_client()
    reviewed(owner)
    job, tag = confirmed_job(owner)
    result = owner.post(endpoint(job, "match"), {"mode": "baseline"}, format="json").json()
    other, _ = signed_client("other@example.invalid")
    reviewed(other)
    assert other.get(ROOT + "jobs/").json()["count"] == 0
    assert other.get(ROOT + "matches/").json()["count"] == 0
    assert other.get(endpoint(job)).status_code == 404
    assert other.patch(endpoint(job), {"title": "Changed"}, format="json", **tag).status_code == 404
    assert other.delete(endpoint(job), **tag).status_code == 404
    assert other.post(endpoint(job, "extract"), {}, format="json", **tag).status_code == 404
    assert other.put(endpoint(job, "requirements"), confirm_payload(job), format="json", **tag).status_code == 404
    assert other.post(endpoint(job, "match"), {"mode": "baseline"}, format="json").status_code == 404
    assert other.get(ROOT + f"matches/{result['id']}/explanation/").status_code == 404
    assert (
        other.post(ROOT + "matches/rank/", {"job_ids": [job["id"]], "mode": "baseline"}, format="json").status_code
        == 404
    )


def test_sensitive_identity_invariance_and_source_privacy():
    owner, _ = signed_client()
    other, _ = signed_client("different@example.invalid")
    rows = []
    for client, identity, organization, summary in (
        (
            owner,
            "Synthetic Person A",
            "Synthetic Employer One",
            "Name Example A, age 25, religion A. Build backend services.",
        ),
        (
            other,
            "Synthetic Person B",
            "Synthetic Employer Two",
            "Name Example B, age 60, religion B. Build backend services.",
        ),
    ):
        client.patch(ROOT + "auth/me/", {"display_name": identity}, format="json")
        profile = CandidateProfile.objects.create(
            user=client_handler_user(client), summary=summary, experience_known=True
        )
        CandidateSkill.objects.create(profile=profile, skill_id=skill_id("python"), note="fictional contact detail")
        WorkExperience.objects.create(
            profile=profile,
            title="Backend Developer",
            organization=organization,
            description="Built backend services.",
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
        )
        candidate = candidate_representation(profile)
        projected = safe_projection(candidate.projection_texts(), {skill_id("python")}, taxonomy())
        job = Job(
            (Requirement(skill_id("python"), "Python", "required"),), 12, "Backend Developer", "Build backend services"
        )
        rows.append((projected, score_match(candidate, job, MONTH, taxonomy(), 0.8, "available")))
    assert rows[0] == rows[1]
    assert rows[0][0] == ("build backend services",)
    assert "fictional contact detail" not in json.dumps(rows[0][1], default=str)


def client_handler_user(client):
    from django.contrib.auth import get_user_model

    email = client.get(ROOT + "auth/me/").json()["email"]
    return get_user_model().objects.get(email=email)
