import runpy
from secrets import token_urlsafe

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse
from django.middleware.security import SecurityMiddleware
from django.test import RequestFactory, override_settings
from packaging.version import Version

from config.settings import base


def test_production_rejects_demo_and_test_tokens(settings, monkeypatch):
    from django.core.management import call_command
    from django.core.management.base import CommandError
    from rest_framework_simplejwt.backends import TokenBackend
    from rest_framework_simplejwt.exceptions import TokenBackendError
    from rest_framework_simplejwt.tokens import AccessToken

    test_token = str(AccessToken())
    monkeypatch.setattr(base, "SECRET_KEY", token_urlsafe(64))
    monkeypatch.setattr(base, "JWT_SIGNING_KEY", token_urlsafe(64))
    monkeypatch.setenv("DATABASE_ENGINE", "postgresql")
    monkeypatch.setenv("POSTGRES_PASSWORD", token_urlsafe(24))
    monkeypatch.setenv("TRUST_HTTPS_PROXY", "true")
    production = runpy.run_module("config.settings.production")
    assert production["SECURE_PROXY_SSL_HEADER"] == ("HTTP_X_FORWARDED_PROTO", "https")
    assert production["REFRESH_COOKIE_SECURE"]
    settings.DEBUG = production["DEBUG"]
    settings.SETTINGS_MODULE = "config.settings.production"
    with pytest.raises(CommandError, match="restricted to debug development"):
        call_command("seed_demo")
    verifier = TokenBackend("HS256", signing_key=production["SIMPLE_JWT"]["SIGNING_KEY"])
    with pytest.raises(TokenBackendError):
        verifier.decode(test_token)


def test_pdf_reader_meets_security_floor():
    import pypdf

    assert Version(pypdf.__version__) >= Version("7.2.0")


@pytest.mark.parametrize("subdomains,preload", [(False, False), (True, False), (True, True), (False, True)])
def test_production_hsts_policy(monkeypatch, subdomains, preload):
    monkeypatch.setattr(base, "SECRET_KEY", token_urlsafe(64))
    monkeypatch.setattr(base, "JWT_SIGNING_KEY", token_urlsafe(64))
    monkeypatch.setattr(base, "ALLOWED_HOSTS", ["testserver"])
    monkeypatch.setenv("DATABASE_ENGINE", "postgresql")
    monkeypatch.setenv("POSTGRES_PASSWORD", token_urlsafe(24))
    monkeypatch.setenv("HSTS_INCLUDE_SUBDOMAINS", str(subdomains))
    monkeypatch.setenv("HSTS_PRELOAD", str(preload))
    if preload and not subdomains:
        with pytest.raises(ImproperlyConfigured, match="HSTS preload"):
            runpy.run_module("config.settings.production")
        return
    config = runpy.run_module("config.settings.production")
    keys = ("SECURE_SSL_REDIRECT", "SECURE_HSTS_SECONDS", "SECURE_HSTS_INCLUDE_SUBDOMAINS", "SECURE_HSTS_PRELOAD")
    with override_settings(**{key: config[key] for key in keys}):
        middleware = SecurityMiddleware(lambda request: HttpResponse())
        request = RequestFactory()
        assert middleware(request.get("/")).status_code == 301
        response = middleware(request.get("/", secure=True))
        header = response["Strict-Transport-Security"]
        assert "max-age=31536000" in header
        assert ("includeSubDomains" in header) == subdomains
        assert ("preload" in header) == preload


def test_development_keeps_loopback_http(monkeypatch):
    monkeypatch.setenv("DATABASE_ENGINE", "sqlite")
    config = runpy.run_module("config.settings.development")
    assert not config["REFRESH_COOKIE_SECURE"]
    assert not config.get("SECURE_SSL_REDIRECT", False)
    assert not config.get("SECURE_HSTS_SECONDS", 0)
