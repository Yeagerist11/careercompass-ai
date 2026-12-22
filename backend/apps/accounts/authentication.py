from uuid import UUID

from django.utils import timezone
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import AuthSession


class SessionJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        try:
            session_id = UUID(str(validated_token["sid"]))
        except (KeyError, ValueError, TypeError):
            raise AuthenticationFailed("Session is invalid.") from None
        if (
            user.deletion_pending
            or not AuthSession.objects.filter(
                pk=session_id, user=user, revoked_at__isnull=True, expires_at__gt=timezone.now()
            ).exists()
        ):
            raise AuthenticationFailed("Session has expired or been revoked.")
        return user


class SessionJWTScheme(OpenApiAuthenticationExtension):
    target_class = "apps.accounts.authentication.SessionJWTAuthentication"
    name = "sessionJwt"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
