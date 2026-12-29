import zipfile
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject
from rest_framework.test import APIClient

from apps.resumes.models import ExtractionSlot, Resume
from apps.resumes.services import taxonomy
from apps.skills.models import CandidateSkill, Skill
from ml.evaluation.synthetic_resumes import DEMO, make_docx, make_pdf
from ml.preprocessing.documents import DOCX_TYPE, DocumentError, extract_document
from ml.preprocessing.resume import analyze, normalize_text, sections
from tests.test_phase41_api import PASSWORD, ROOT, csrf, revision, signed_client

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def isolated_storage(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "private"
    cache.clear()
    yield
    cache.clear()


def upload(client, path):
    return client.post(
        ROOT + "resumes/", {"file": SimpleUploadedFile(path.name, path.read_bytes())}, format="multipart"
    )


def endpoint(resume_id, action=""):
    return f"{ROOT}resumes/{resume_id}/" + (f"{action}/" if action else "")


@pytest.fixture
def resume_file(tmp_path):
    path = tmp_path / "synthetic.docx"
    make_docx(path, DEMO)
    return path


@pytest.mark.parametrize("extension", ["pdf", "docx"])
def test_valid_document_upload_extract_private(client, tmp_path, extension, settings):
    owner, _ = signed_client()
    path = tmp_path / f"candidate.{extension}"
    if extension == "pdf":
        make_pdf(path, [DEMO[:6], DEMO[6:]])
    else:
        make_docx(path, DEMO)
    response = upload(owner, path)
    assert response.status_code == 201, response.content
    item = Resume.objects.get(pk=response.json()["id"])
    stored = Path(settings.MEDIA_ROOT) / item.storage_key
    assert stored.read_bytes() == path.read_bytes() and stored.name != path.name
    assert "storage_key" not in response.json() and "sha256" not in response.json()
    assert client.get(f"/private-media/{item.storage_key}").status_code == 404
    result = owner.post(endpoint(item.pk, "extract"), {}, format="json")
    assert result.status_code == 200, result.content
    draft = result.json()["draft"]
    assert draft["personal"]["email"] == "candidate@example.invalid"
    assert {"Python", "scikit-learn", "PostgreSQL"} <= {skill["name"] for skill in draft["skills"]}
    assert draft["education"][0]["institution"] == "Synthetic Institute"
    assert "extracted_text" not in result.json()
    assert owner.get(ROOT + "profile/").json()["skills"] == []


def test_unwritable_storage_returns_safe_error(monkeypatch, resume_file):
    from django.core.files.storage import FileSystemStorage

    def denied(*args, **kwargs):
        raise PermissionError("private storage path")

    owner, _ = signed_client()
    monkeypatch.setattr(FileSystemStorage, "save", denied)
    response = upload(owner, resume_file)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "resume_storage_unavailable"
    assert b"private storage path" not in response.content
    assert not Resume.objects.exists()


def test_invalid_oversized_and_empty_upload(settings):
    owner, _ = signed_client()
    bad = SimpleUploadedFile("unsafe.pdf", b"not a PDF")
    assert owner.post(ROOT + "resumes/", {"file": bad}, format="multipart").status_code == 415
    settings.RESUME_MAX_BYTES = 16
    assert (
        owner.post(
            ROOT + "resumes/", {"file": SimpleUploadedFile("big.pdf", b"%PDF-" + b"0" * 20)}, format="multipart"
        ).status_code
        == 413
    )
    assert (
        owner.post(ROOT + "resumes/", {"file": SimpleUploadedFile("empty.docx", b"")}, format="multipart").status_code
        == 400
    )
    assert Resume.objects.count() == 0


@pytest.mark.parametrize(
    "kind, expected",
    [
        ("malformed", "malformed"),
        ("blank_pdf", "empty"),
        ("scanned_pdf", "ocr_required"),
        ("blank_docx", "empty"),
        ("encrypted", "encrypted"),
        ("unsafe_archive", "unsafe_docx"),
    ],
)
def test_parse_failure_retained_and_retryable(tmp_path, kind, expected):
    owner, _ = signed_client()
    path = tmp_path / ("fixture.docx" if kind in {"blank_docx", "unsafe_archive"} else "fixture.pdf")
    if kind == "malformed":
        path.write_bytes(b"%PDF-1.7\nmalformed")
    elif kind == "blank_docx":
        make_docx(path, [])
    elif kind == "unsafe_archive":
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("[Content_Types].xml", "<Types/>")
            archive.writestr("word/document.xml", "<!DOCTYPE bad><bad/>")
    else:
        writer = PdfWriter()
        page = writer.add_blank_page(width=100, height=100)
        if kind == "scanned_pdf":
            image = DecodedStreamObject()
            image.update(
                {
                    NameObject("/Type"): NameObject("/XObject"),
                    NameObject("/Subtype"): NameObject("/Image"),
                    NameObject("/Width"): NumberObject(1),
                    NameObject("/Height"): NumberObject(1),
                    NameObject("/ColorSpace"): NameObject("/DeviceGray"),
                    NameObject("/BitsPerComponent"): NumberObject(8),
                }
            )
            image.set_data(b"\x80")
            page[NameObject("/Resources")] = DictionaryObject(
                {NameObject("/XObject"): DictionaryObject({NameObject("/Im0"): writer._add_object(image)})}
            )
            content = DecodedStreamObject()
            content.set_data(b"q 100 0 0 100 0 0 cm /Im0 Do Q")
            page.replace_contents(content)
        if kind == "encrypted":
            writer.encrypt("synthetic-only")
        writer.write(path)
    item = upload(owner, path).json()
    response = owner.post(endpoint(item["id"], "extract"), {}, format="json")
    assert response.status_code == 422, response.content
    failed = owner.get(endpoint(item["id"], "analysis")).json()
    assert failed["resume"]["status"] == "failed"
    assert failed["resume"]["error_code"] == expected
    assert failed["draft"] is None
    assert ExtractionSlot.objects.filter(resume__isnull=True).count() == 2


def test_cross_user_access_and_schema(resume_file):
    owner, _ = signed_client()
    other, _ = signed_client("other@example.invalid")
    item = upload(owner, resume_file).json()
    assert APIClient().get(ROOT + "resumes/").status_code == 401
    assert other.get(ROOT + "resumes/").json()["count"] == 0
    for action, method, payload in [
        ("analysis", "get", None),
        ("analysis", "patch", {"analysis_revision": 1}),
        ("extract", "post", {}),
        ("confirm", "post", {"analysis_revision": 1}),
        ("", "delete", None),
    ]:
        response = getattr(other, method)(endpoint(item["id"], action), payload, format="json")
        assert response.status_code == 404, response.content


def test_aliases_boundaries_sections_and_quality():
    text = "Synthetic Candidate\nTechnical Skills:\nReactJS, Postgres, sklearn, JS, ML, DRF, K8s, C++, C#, .NET, Node.js, R\nProjects\n- Go to market, R&D, JavaScript, NoSQL, go faster.\nEducation\nDegree | Example Institute"
    result = analyze(text, taxonomy())
    names = {item["name"] for item in result["skills"]}
    assert {
        "React",
        "PostgreSQL",
        "scikit-learn",
        "JavaScript",
        "Machine Learning",
        "Django REST Framework",
        "Kubernetes",
        "C++",
        "C#",
        ".NET",
        "Node.js",
        "R",
    } <= names
    assert not {"Java", "SQL", "C", "Go"} & names
    assert len(result["skills"]) == len(names)
    assert sections(text)["education"] == ["Degree | Example Institute"]
    assert normalize_text("C++\u00a0 C#\t.NET") == "C++ C# .NET"
    assert not next(item for item in result["quality"] if item["key"] == "contact")["passed"]
    assert result["suggestions"]


def test_review_confirm_idempotence_and_deletion(resume_file, settings):
    owner, _ = signed_client()
    item = upload(owner, resume_file).json()
    id = item["id"]
    draft = owner.post(endpoint(id, "extract"), {}, format="json").json()
    python = Skill.objects.get(slug="python")
    owner.post(
        ROOT + "profile/skills/",
        {"skill_id": str(python.pk), "proficiency": "advanced"},
        format="json",
        **revision(owner),
    )
    record = {"institution": "Corrected Synthetic Institute", "qualification": "BSc", "field": "Statistics"}
    correction = owner.patch(
        endpoint(id, "analysis"),
        {"analysis_revision": draft["resume"]["analysis_revision"], "education": [record]},
        format="json",
    )
    assert correction.status_code == 200, correction.content
    corrected = correction.json()
    assert corrected["draft"]["education"][0]["institution"] == record["institution"]
    body = {
        "analysis_revision": corrected["resume"]["analysis_revision"],
        "education": [record],
        "skills": [{"skill_id": str(python.pk), "include": True, "confirmation_state": "confirmed"}],
        "include_summary": True,
    }
    header = revision(owner)
    response = owner.post(endpoint(id, "confirm"), body, format="json", **header)
    assert response.status_code == 200, response.content
    profile = response.json()["profile"]
    assert len(profile["skills"]) == 1 and len(profile["skills"][0]["evidence"]) == 2
    assert profile["education"][0]["source_resume_id"] == id
    assert profile["summary_source_id"] == id
    assert owner.post(endpoint(id, "confirm"), body, format="json", **header).status_code == 200
    assert CandidateSkill.objects.count() == 2
    assert owner.get(ROOT + "profile/skills/").json()["count"] == 1
    assert owner.get(ROOT + "profile/").json()["revision"] == profile["revision"]
    path = Path(settings.MEDIA_ROOT) / Resume.objects.get(pk=id).storage_key
    assert owner.delete(endpoint(id)).status_code == 204
    assert not path.exists()
    final = owner.get(ROOT + "profile/").json()
    assert final["education"] == [] and final["summary"] == ""
    assert final["skills"][0]["evidence"][0]["proficiency"] == "advanced"
    assert len(final["skills"][0]["evidence"]) == 1


def test_account_delete_removes_files(resume_file, settings):
    owner, _ = signed_client()
    item = upload(owner, resume_file).json()
    path = Path(settings.MEDIA_ROOT) / Resume.objects.get(pk=item["id"]).storage_key
    response = owner.delete(ROOT + "auth/me/", {"password": PASSWORD}, format="json", **csrf(owner))
    assert response.status_code == 204 and not path.exists() and not Resume.objects.exists()


def test_duplicate_independent_records_and_stale_import(resume_file):
    owner, _ = signed_client()
    item = upload(owner, resume_file).json()
    resume_id = item["id"]
    result = owner.post(endpoint(resume_id, "extract"), {}, format="json").json()
    record = {"institution": "Synthetic Institute", "qualification": "BSc Statistics", "field": ""}
    header = revision(owner)
    assert owner.post(ROOT + "profile/education/", record, format="json", **header).status_code == 201
    payload = {"analysis_revision": result["resume"]["analysis_revision"], "education": [record]}
    assert owner.post(endpoint(resume_id, "confirm"), payload, format="json", **header).status_code == 409
    assert owner.patch(endpoint(resume_id, "analysis"), {"analysis_revision": 0}, format="json").status_code == 409
    response = owner.post(endpoint(resume_id, "confirm"), payload, format="json", **revision(owner))
    assert response.status_code == 200 and response.json()["duplicates_skipped"] == 1
    assert owner.delete(endpoint(resume_id)).status_code == 204
    education = owner.get(ROOT + "profile/").json()["education"]
    assert len(education) == 1 and education[0]["source_resume_id"] is None


def test_account_pending_cleanup_blocks_access(resume_file, monkeypatch, settings):
    from django.contrib.auth import get_user_model
    from django.core.files.storage import FileSystemStorage
    from django.core.management import call_command

    owner, _ = signed_client()
    item = upload(owner, resume_file).json()
    path = Path(settings.MEDIA_ROOT) / Resume.objects.get(pk=item["id"]).storage_key
    with monkeypatch.context() as patch:

        def unavailable(*args):
            raise OSError("synthetic cleanup failure")

        patch.setattr(FileSystemStorage, "delete", unavailable)
        response = owner.delete(ROOT + "auth/me/", {"password": PASSWORD}, format="json", **csrf(owner))
        assert response.status_code == 202 and path.exists()
        assert owner.get(ROOT + "resumes/").status_code == 401
        assert get_user_model().objects.filter(deletion_pending=True, is_active=False).count() == 1
    call_command("recover_resume_cleanup")
    assert not path.exists() and not Resume.objects.exists() and not get_user_model().objects.exists()


def test_cleanup_retry_and_expired_lease(resume_file, monkeypatch, settings):
    owner, _ = signed_client()
    item = upload(owner, resume_file).json()
    resume = Resume.objects.get(pk=item["id"])
    slot = ExtractionSlot.objects.first()
    slot.resume, slot.expires_at = resume, timezone.now() - timedelta(seconds=1)
    slot.save()
    resume.status = "extracting"
    resume.save()
    from django.core.files.storage import FileSystemStorage

    original = FileSystemStorage.delete
    with monkeypatch.context() as patch:

        def unavailable(*args):
            raise OSError("synthetic failure")

        patch.setattr(FileSystemStorage, "delete", unavailable)
        assert owner.delete(endpoint(resume.pk)).status_code == 202
        assert owner.get(endpoint(resume.pk, "analysis")).status_code == 404
        assert Resume.objects.get(pk=resume.pk).status == "deleting"
    assert FileSystemStorage.delete == original
    assert owner.delete(endpoint(resume.pk)).status_code == 204
    assert not (Path(settings.MEDIA_ROOT) / resume.storage_key).exists()


def test_archive_expansion_and_table(tmp_path):
    path = tmp_path / "table.docx"
    make_docx(path, ["Skills"], [("Python", "SQL")])
    text, warnings = extract_document(path, DOCX_TYPE)
    assert "Python | SQL" in text and warnings
    path = tmp_path / "too-many.docx"
    with zipfile.ZipFile(path, "w") as archive:
        for index in range(101):
            archive.writestr(str(index), b"x")
    with pytest.raises(DocumentError, match="limits"):
        extract_document(path, DOCX_TYPE)
