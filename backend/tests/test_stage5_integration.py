"""Exercise the live encoder and configured fallback across all three scoring surfaces."""

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.accounts.models import AuthSession
from apps.resumes.models import Resume
from ml.embeddings.encoder import load_encoder
from tests.test_phase41_api import ROOT, revision, signed_client
from tests.test_phase43_matching import confirmed_job, endpoint, reviewed, skill_id
from tests.test_phase47_simulator import database_state, scenario

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def reset_throttles():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.parametrize("enabled", [True, False], ids=["local-model", "configured-fallback"])
def test_cross_service_scores_with_real_runtime(monkeypatch, enabled):
    monkeypatch.setenv("SEMANTIC_ENABLED", str(enabled).lower())
    load_encoder.cache_clear()
    try:
        owner, _ = signed_client()
        reviewed(owner)
        # A skill-only profile has no safe action/object phrases for the semantic encoder.
        assert (
            owner.patch(
                ROOT + "profile/",
                {"summary": "Build backend services and optimize database queries."},
                format="json",
                **revision(owner),
            ).status_code
            == 200
        )
        assert (
            owner.post(
                ROOT + "profile/confirm/", {"experience_known": False}, format="json", **revision(owner)
            ).status_code
            == 200
        )
        job, _ = confirmed_job(owner)
        response = owner.post(endpoint(job, "match"), {"mode": "auto"}, format="json")
        assert response.status_code == 200, response.content
        report = response.json()
        if enabled:
            assert report["mode"] == "semantic" and report["semantic_reason"] == "available"
        else:
            assert report["mode"] == "baseline" and report["semantic_reason"] == "semantic_disabled"
        url = f"{ROOT}matches/{report['id']}/gaps/"
        rows = owner.get(url).json()["results"]
        selected = ["django", "postgresql", "docker"]
        before = database_state()
        preview = owner.post(url + "preview/", {"skill_ids": [skill_id(s) for s in selected]}, format="json").json()
        simulated = scenario(owner, [job], selected, mode="auto")["results"][0]

        def numeric_factors(items):
            return [{k: v for k, v in factor.items() if k != "reason_code"} for factor in items]

        assert numeric_factors(simulated["before"]["factors"]) == numeric_factors(report["factors"])
        assert simulated["before"]["gaps"] == report["gaps"]
        assert numeric_factors(simulated["after"]["factors"]) == numeric_factors(preview["factors"])
        assert simulated["before"]["score"] == preview["before"] == report["score"]
        assert simulated["after"]["score"] == preview["after"]
        assert simulated["delta"] == pytest.approx(sum(row["improvement_points"] for row in rows), abs=0.0002)
        assert simulated["after"]["factors"][2:] == simulated["before"]["factors"][2:]
        assert all(row["status"] == "matched" for row in simulated["after"]["gaps"])
        assert database_state() == before
        # Keep the diagnostic discrepancy visible for Stage 6 after verifying the numeric invariants.
        assert simulated["before"]["factors"] == report["factors"]
    finally:
        load_encoder.cache_clear()


def test_private_resume_and_dashboard_after_session_revocation(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "private"
    owner, _ = signed_client()
    reviewed(owner)
    fixture = settings.BASE_DIR.parent / "experiments/datasets/synthetic-resumes-v1/dev-data-science.docx"
    upload = owner.post(
        ROOT + "resumes/", {"file": SimpleUploadedFile(fixture.name, fixture.read_bytes())}, format="multipart"
    )
    assert upload.status_code == 201
    resume = Resume.objects.get(pk=upload.json()["id"])
    assert (settings.MEDIA_ROOT / resume.storage_key).is_file()
    url = f"{ROOT}resumes/{resume.pk}/analysis/"
    other, _ = signed_client("stage5-isolation@example.invalid")
    assert other.get(url).status_code == 404
    assert other.get(ROOT + "dashboard/").json()["latest_resume"] is None
    assert APIClient().get("/private-media/" + resume.storage_key).status_code == 404
    assert owner.get(url).status_code == 200
    assert owner.get(ROOT + "dashboard/").json()["latest_resume"]["id"] == str(resume.pk)
    AuthSession.objects.filter(user=resume.profile.user).update(expires_at=resume.created_at)
    for path in (
        url,
        ROOT + "dashboard/",
        ROOT + "resumes/",
        ROOT + "matches/",
        ROOT + "roadmaps/",
        ROOT + "assessment-attempts/",
    ):
        assert owner.get(path).status_code == 401
