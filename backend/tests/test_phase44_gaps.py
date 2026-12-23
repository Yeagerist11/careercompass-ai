import pytest
from django.core.cache import cache

from apps.matching.models import MatchResult
from apps.profiles.models import CandidateProfile
from apps.resumes.models import Resume
from apps.skills.models import CandidateSkill
from tests.test_phase41_api import ROOT, revision, signed_client
from tests.test_phase43_matching import confirmed_job, endpoint, reviewed, skill_id

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def clear_throttles():
    cache.clear()
    yield
    cache.clear()


def test_gap_priorities_and_read_only_preview():
    owner, _ = signed_client()
    reviewed(owner)
    job, _ = confirmed_job(owner)
    result = owner.post(endpoint(job, "match"), {"mode": "baseline"}, format="json").json()
    url = f"{ROOT}matches/{result['id']}/gaps/"
    rows = owner.get(url).json()["results"]
    assert {row["name"]: row["status"] for row in rows} == {
        "Python": "matched",
        "Django": "missing",
        "PostgreSQL": "missing",
        "Docker": "missing",
    }
    priorities = owner.get(url + "priorities/").json()["results"]
    assert [row["priority"] for row in priorities] == ["required", "required", "preferred"]
    before = list(CandidateSkill.objects.values())
    response = owner.post(url + "preview/", {"skill_ids": [skill_id("django"), skill_id("docker")]}, format="json")
    assert response.status_code == 200, response.content
    assert response.json()["delta"] == pytest.approx(31.25)
    assert response.json()["after"] == pytest.approx(48.4375)
    assert list(CandidateSkill.objects.values()) == before
    assert MatchResult.objects.count() == 1
    assert owner.post(url + "preview/", {"skill_ids": [skill_id("python")]}, format="json").status_code == 400
    assert owner.post(url + "preview/", {"skill_ids": [skill_id("django")] * 2}, format="json").status_code == 400
    other, _ = signed_client("other-gap@example.invalid")
    assert other.get(url).status_code == 404
    assert other.post(url + "preview/", {"skill_ids": [skill_id("django")]}, format="json").status_code == 404
    owner.patch(ROOT + "profile/", {"summary": "Updated summary"}, format="json", **revision(owner))
    assert owner.get(url).json()["stale"] is True
    assert owner.post(url + "preview/", {"skill_ids": [skill_id("django")]}, format="json").status_code == 409


def test_common_gaps_deduplicate_jobs_and_preserve_scope():
    owner, _ = signed_client()
    reviewed(owner)
    confirmed_job(owner, "Backend One")
    confirmed_job(owner, "Backend Two")
    response = owner.get(ROOT + "matches/gaps/common/").json()
    assert response["jobs"] == 2
    assert {row["name"]: row["required_jobs"] for row in response["results"]} == {
        "Django": 2,
        "PostgreSQL": 2,
        "Docker": 0,
    }
    other, _ = signed_client("other-common@example.invalid")
    assert other.get(ROOT + "matches/gaps/common/").json() == {"jobs": 0, "results": []}


def test_unverified_resume_evidence_is_classified_and_filtered():
    owner, _ = signed_client()
    reviewed(owner)
    profile = CandidateProfile.objects.get()
    resume = Resume.objects.create(
        profile=profile,
        storage_key="synthetic",
        original_name="synthetic.pdf",
        media_type="application/pdf",
        size_bytes=1,
        sha256="a" * 64,
    )
    CandidateSkill.objects.create(
        profile=profile,
        skill_id=skill_id("django"),
        source_type="resume",
        confirmation_state="draft",
        resume=resume,
    )
    job, _ = confirmed_job(owner)
    result = owner.post(endpoint(job, "match"), {"mode": "baseline"}, format="json").json()
    url = f"{ROOT}matches/{result['id']}/gaps/"
    rows = owner.get(url, {"status": "unverified", "priority": "required"}).json()["results"]
    assert len(rows) == 1
    assert rows[0]["classification"] == "unverified"
    assert rows[0]["strength"] == 0.5
    common = owner.get(ROOT + "matches/gaps/common/").json()["results"]
    assert next(row for row in common if row["name"] == "Django")["classification"] == "unverified"
