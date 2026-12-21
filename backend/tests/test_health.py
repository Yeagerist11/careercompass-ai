from unittest.mock import patch

import pytest
from django.apps import apps
from django.db import DatabaseError, connection
from django.urls import reverse
from rest_framework.test import APIClient


def test_django_startup():
    assert apps.ready
    assert apps.get_model("accounts", "User").USERNAME_FIELD == "email"


def test_health_endpoint():
    response = APIClient().get(reverse("health"))
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "CareerCompass API"}


@pytest.mark.django_db
def test_database_readiness():
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        assert cursor.fetchone() == (1,)
    response = APIClient().get(reverse("health-ready"))
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": connection.vendor,
        "temporary_fallback": connection.vendor == "sqlite",
    }


def test_readiness_reports_failure_without_leaking_errors():
    with patch("config.health.connection.cursor", side_effect=DatabaseError("private connection detail")):
        response = APIClient().get(reverse("health-ready"))
    assert response.status_code == 503
    assert response.json()["status"] == "unavailable"
    assert "private connection detail" not in response.content.decode()


def test_openapi_schema():
    response = APIClient().get(reverse("schema"), HTTP_ACCEPT="application/json")
    assert response.status_code == 200
    assert "/api/v1/health/" in response.json()["paths"]
