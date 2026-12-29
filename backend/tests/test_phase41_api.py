import hashlib
from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.accounts.models import AuthSession, User
from apps.accounts.views import COOKIE
from apps.jobs.models import JobRole
from apps.profiles.models import CandidateProfile
from apps.skills.models import CandidateSkill, Skill

pytestmark = pytest.mark.django_db
ROOT = "/api/v1/"
PASSWORD = "Synthetic-workspace!2026"


@pytest.fixture(autouse=True)
def reset_throttles():
    cache.clear()
    yield
    cache.clear()


def csrf(client):
    response = client.get(ROOT + "auth/csrf/")
    assert response.status_code == 200
    return {"HTTP_X_CSRFTOKEN": response.json()["csrf_token"]}


def register(email="a@example.invalid", password=PASSWORD, client=None):
    client = client or APIClient(enforce_csrf_checks=True)
    response = client.post(
        ROOT + "auth/register/",
        {
            "email": email,
            "display_name": "Synthetic Candidate",
            "password": password,
        },
        format="json",
        **csrf(client),
    )
    return client, response


def signed_client(email="a@example.invalid"):
    client, response = register(email)
    assert response.status_code == 201, response.json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
    return client, response


def assert_error(response, expected):
    assert response.status_code == expected, response.content
    body = response.json()
    assert set(body) == {"error", "request_id"}
    assert set(body["error"]) == {"code", "message", "fields"}


def create_profile(client):
    role = JobRole.objects.get(slug="data-scientist")
    response = client.post(
        ROOT + "profile/",
        {"headline": "Synthetic analyst", "target_role_ids": [str(role.pk)], "primary_role_id": str(role.pk)},
        format="json",
    )
    assert response.status_code == 201, response.content
    return response


def revision(client):
    response = client.get(ROOT + "profile/")
    assert response.status_code == 200, response.content
    return {"HTTP_IF_MATCH": response["ETag"]}


def test_registration_cookie_and_password_hash():
    client, response = register("  CASE@EXAMPLE.INVALID ")
    assert response.status_code == 201, response.content
    assert response.json()["user"]["email"] == "case@example.invalid"
    assert "refresh" not in response.json() and "password" not in response.json()["user"]
    cookie = response.cookies[COOKIE]
    assert cookie["httponly"] and cookie["samesite"] == "Lax" and cookie["path"] == "/api/v1/auth/"
    assert "no-store" in response["Cache-Control"]
    user = User.objects.get(email="case@example.invalid")
    assert user.check_password(PASSWORD) and user.password != PASSWORD
    token = RefreshToken(cookie.value)
    session = AuthSession.objects.get(pk=token["sid"])
    assert session.refresh_jti_hash == hashlib.sha256(token["jti"].encode()).hexdigest()
    assert client.get(ROOT + "auth/me/").status_code == 401


def test_duplicate_email_and_weak_password():
    _, response = register()
    assert response.status_code == 201
    _, duplicate = register("A@EXAMPLE.INVALID")
    assert_error(duplicate, 409)
    _, weak = register("weak@example.invalid", "1234")
    assert_error(weak, 400)
    assert "password" in weak.json()["error"]["fields"]


def test_registration_password_length_boundary():
    _, short = register(password="Q7!pL2x")
    assert_error(short, 400)
    assert "password" in short.json()["error"]["fields"]
    _, accepted = register(password="Q7!pL2xZ")
    assert accepted.status_code == 201


def test_csrf_required_and_untrusted_origin_rejected():
    client = APIClient(enforce_csrf_checks=True)
    payload = {"email": "a@example.invalid", "display_name": "Synthetic", "password": PASSWORD}
    assert_error(client.post(ROOT + "auth/register/", payload, format="json"), 403)
    assert_error(
        client.post(
            ROOT + "auth/register/", payload, format="json", **csrf(client), HTTP_ORIGIN="https://untrusted.invalid"
        ),
        403,
    )


def test_login_invalid_credentials_and_current_user():
    register()
    client = APIClient(enforce_csrf_checks=True)
    invalid = client.post(
        ROOT + "auth/login/", {"email": "a@example.invalid", "password": "incorrect"}, format="json", **csrf(client)
    )
    assert_error(invalid, 401)
    response = client.post(
        ROOT + "auth/login/", {"email": "a@example.invalid", "password": PASSWORD}, format="json", **csrf(client)
    )
    assert response.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
    assert client.get(ROOT + "auth/me/").json()["email"] == "a@example.invalid"
    assert client.get(ROOT + "profile/").status_code == 404


def test_rotation_replay_revokes_access_and_refresh():
    client, original = signed_client()
    old_cookie = original.cookies[COOKIE].value
    initial = RefreshToken(old_cookie)
    response = client.post(ROOT + "auth/refresh/", {}, format="json", **csrf(client))
    assert response.status_code == 200, response.content
    rotated = RefreshToken(response.cookies[COOKIE].value)
    assert rotated["jti"] != initial["jti"] and rotated["exp"] == initial["exp"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.json()['access']}")
    assert client.get(ROOT + "auth/me/").status_code == 200
    client.cookies[COOKIE] = old_cookie
    replay = client.post(ROOT + "auth/refresh/", {}, format="json", **csrf(client))
    assert_error(replay, 401)
    assert AuthSession.objects.get(pk=rotated["sid"]).revoked_at is not None
    assert_error(client.get(ROOT + "auth/me/"), 401)
    client.cookies[COOKIE] = str(rotated)
    assert_error(client.post(ROOT + "auth/refresh/", {}, format="json", **csrf(client)), 401)


def test_expired_access_refresh_type_and_absolute_session_expiry():
    client, original = signed_client()
    access = AccessToken(original.json()["access"])
    access.set_exp(from_time=timezone.now(), lifetime=timedelta(seconds=-1))
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    assert_error(client.get(ROOT + "auth/me/"), 401)
    refreshed = client.post(ROOT + "auth/refresh/", {}, format="json", **csrf(client))
    assert refreshed.status_code == 200
    good_cookie = refreshed.cookies[COOKIE].value
    client.cookies[COOKIE] = refreshed.json()["access"]
    assert_error(client.post(ROOT + "auth/refresh/", {}, format="json", **csrf(client)), 401)
    client.cookies[COOKIE] = good_cookie
    session = AuthSession.objects.get(pk=RefreshToken(good_cookie)["sid"])
    session.expires_at = timezone.now() - timedelta(seconds=1)
    session.save(update_fields=["expires_at"])
    assert_error(client.post(ROOT + "auth/refresh/", {}, format="json", **csrf(client)), 401)


def test_logout_revokes_bearer_when_cookie_missing():
    client, _ = signed_client()
    del client.cookies[COOKIE]
    assert client.post(ROOT + "auth/logout/", {}, format="json", **csrf(client)).status_code == 204
    assert_error(client.get(ROOT + "auth/me/"), 401)


def test_logout_and_password_change_revoke_sessions():
    client, _ = signed_client()
    assert client.post(ROOT + "auth/logout/", {}, format="json", **csrf(client)).status_code == 204
    assert_error(client.get(ROOT + "auth/me/"), 401)
    assert client.post(ROOT + "auth/logout/", {}, format="json", **csrf(client)).status_code == 204
    first = client.post(
        ROOT + "auth/login/", {"email": "a@example.invalid", "password": PASSWORD}, format="json", **csrf(client)
    )
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {first.json()['access']}")
    second = APIClient(enforce_csrf_checks=True)
    result = second.post(
        ROOT + "auth/login/", {"email": "a@example.invalid", "password": PASSWORD}, format="json", **csrf(second)
    )
    second.credentials(HTTP_AUTHORIZATION=f"Bearer {result.json()['access']}")
    replacement = "N6!vT9kW"
    assert (
        client.post(
            ROOT + "auth/password/",
            {"current_password": PASSWORD, "new_password": replacement},
            format="json",
            **csrf(client),
        ).status_code
        == 204
    )
    assert_error(second.get(ROOT + "auth/me/"), 401)
    assert User.objects.get(email="a@example.invalid").check_password(replacement)


def test_profile_revision_and_validation():
    client, _ = signed_client()
    created = create_profile(client)
    assert_error(client.post(ROOT + "profile/", {}, format="json"), 409)
    assert_error(client.patch(ROOT + "profile/", {"headline": "Change"}, format="json"), 428)
    update = client.patch(
        ROOT + "profile/",
        {"summary": "Synthetic summary", "available_hours_per_week": 5},
        format="json",
        HTTP_IF_MATCH=created["ETag"],
    )
    assert update.status_code == 200 and update.json()["revision"] == 2
    assert update.json()["summary"] == "Synthetic summary"
    assert_error(
        client.patch(ROOT + "profile/", {"headline": "Stale"}, format="json", HTTP_IF_MATCH=created["ETag"]), 409
    )
    assert_error(
        client.patch(ROOT + "profile/", {"available_hours_per_week": 99}, format="json", **revision(client)), 400
    )
    assert_error(
        client.patch(ROOT + "profile/", {"user_id": str(User.objects.first().pk)}, format="json", **revision(client)),
        400,
    )
    assert_error(
        client.post(ROOT + "profile/confirm/", {"experience_known": True}, format="json", **revision(client)), 400
    )


ITEMS = [
    (
        "education",
        {"institution": "Synthetic College", "qualification": "Degree", "field": "Computing"},
        {"field": "Data"},
    ),
    (
        "experience",
        {"organization": "Synthetic Studio", "title": "Intern", "description": "Reviewed data"},
        {"title": "Analyst"},
    ),
    ("projects", {"title": "Synthetic project", "description": "Sample"}, {"description": "Updated"}),
    ("certifications", {"name": "Synthetic course", "issuer": "Synthetic provider"}, {"issuer": "Updated issuer"}),
]


@pytest.mark.parametrize("resource,body,edit", ITEMS)
def test_nested_crud_and_cross_user_access(resource, body, edit):
    a, _ = signed_client("a@example.invalid")
    b, _ = signed_client("b@example.invalid")
    create_profile(a)
    create_profile(b)
    url = ROOT + f"profile/{resource}/"
    created = a.post(url, body, format="json", **revision(a))
    assert created.status_code == 201, created.content
    detail = url + created.json()["id"] + "/"
    assert a.get(detail).status_code == 200
    assert a.get(url).json()["count"] == 1
    assert b.get(url).json()["count"] == 0
    assert b.get(detail).status_code == 404
    assert b.patch(detail, edit, format="json", **revision(b)).status_code == 404
    assert b.delete(detail, **revision(b)).status_code == 404
    changed = a.patch(detail, edit, format="json", **revision(a))
    assert changed.status_code == 200 and all(changed.json()[k] == v for k, v in edit.items())
    assert changed.json()["source_resume_id"] is None
    assert a.delete(detail, **revision(a)).status_code == 204
    assert a.get(url).json()["count"] == 0


def test_skill_management_confirmation_and_ownership():
    a, _ = signed_client("a@example.invalid")
    b, _ = signed_client("b@example.invalid")
    create_profile(a)
    create_profile(b)
    skill = Skill.objects.get(slug="python")
    url = ROOT + "profile/skills/"
    data = {"skill_id": str(skill.pk), "proficiency": "beginner"}
    created = a.post(url, data, format="json", **revision(a))
    assert created.status_code == 201, created.content
    evidence = created.json()["evidence"][0]
    assert created.json()["status"] == "self_reported" and created.json()["assessment_score"] is None
    assert evidence["source_type"] == "manual" and evidence["proficiency"] == "beginner"
    assert_error(a.post(url, data, format="json", **revision(a)), 409)
    assert_error(a.post(url, {**data, "source_type": "assessment"}, format="json", **revision(a)), 400)
    detail = url + evidence["id"] + "/"
    assert b.patch(detail, {"note": "Other"}, format="json", **revision(b)).status_code == 404
    assert b.delete(detail, **revision(b)).status_code == 404
    assert a.patch(detail, {"proficiency": "intermediate"}, format="json", **revision(a)).status_code == 200
    confirm = a.post(ROOT + "profile/confirm/", {"experience_known": True}, format="json", **revision(a))
    assert confirm.status_code == 200 and confirm.json()["profile_confirmed_at"] is not None
    assert a.delete(detail, **revision(a)).status_code == 204
    assert a.get(ROOT + "profile/").json()["profile_confirmed_at"] is None


def test_catalogs_and_child_validation():
    client, _ = signed_client()
    create_profile(client)
    assert client.get(ROOT + "roles/?q=Data").json()["count"] >= 2
    assert client.get(ROOT + "skills/?q=Python").json()["results"][0]["name"] == "Python"
    assert_error(
        client.post(
            ROOT + "profile/education/",
            {"institution": "College", "qualification": "Degree", "start_date": "2024-01-01", "end_date": "2023-01-01"},
            format="json",
            **revision(client),
        ),
        400,
    )
    assert_error(
        client.post(
            ROOT + "profile/projects/",
            {"title": "Project", "url": "ftp://example.invalid/file"},
            format="json",
            **revision(client),
        ),
        400,
    )


def test_account_delete_cascades_and_preserves_other_owner():
    a, _ = signed_client("a@example.invalid")
    b, _ = signed_client("b@example.invalid")
    create_profile(a)
    create_profile(b)
    skill = Skill.objects.get(slug="python")
    a.post(ROOT + "profile/skills/", {"skill_id": str(skill.pk)}, format="json", **revision(a))
    assert_error(a.delete(ROOT + "auth/me/", {"password": "wrong"}, format="json", **csrf(a)), 400)
    assert a.delete(ROOT + "auth/me/", {"password": PASSWORD}, format="json", **csrf(a)).status_code == 204
    assert not User.objects.filter(email="a@example.invalid").exists()
    assert CandidateSkill.objects.count() == 0 and CandidateProfile.objects.count() == 1
    assert AuthSession.objects.count() == 1
    assert_error(a.get(ROOT + "profile/"), 401)
    assert b.get(ROOT + "profile/").status_code == 200
