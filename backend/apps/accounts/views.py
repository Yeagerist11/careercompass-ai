from django.conf import settings
from django.db import transaction
from django.middleware.csrf import get_token, rotate_token
from django.utils import timezone
from drf_spectacular.utils import OpenApiExample, extend_schema
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from config.api import Conflict

from . import services
from .authentication import SessionJWTAuthentication
from .models import User
from .serializers import (
    AuthSerializer,
    CsrfSerializer,
    DeleteAccountSerializer,
    EmptySerializer,
    LoginSerializer,
    PasswordSerializer,
    RegisterSerializer,
    UserSerializer,
)
from .throttles import (
    LoginAccountThrottle,
    LoginIPThrottle,
    RefreshSessionThrottle,
    RefreshThrottle,
    RegisterThrottle,
    SensitiveThrottle,
)

COOKIE = "careercompass_refresh"
COOKIE_PATH = "/api/v1/auth/"


def require_csrf(request):
    try:
        SessionAuthentication().enforce_csrf(request)
    except PermissionDenied:
        raise PermissionDenied("CSRF validation failed.") from None


def token_response(refresh, body, http_status=200):
    response = Response(body, status=http_status)
    response.set_cookie(
        COOKIE,
        str(refresh),
        httponly=True,
        secure=settings.REFRESH_COOKIE_SECURE,
        samesite="Lax",
        path=COOKIE_PATH,
        max_age=max(0, refresh["exp"] - int(timezone.now().timestamp())),
    )
    return response


def clear_cookie(response):
    response.set_cookie(
        COOKIE, "", max_age=0, path=COOKIE_PATH, secure=settings.REFRESH_COOKIE_SECURE, httponly=True, samesite="Lax"
    )
    return response


class PublicAuthView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get_authenticate_header(self, request):
        return "Bearer"

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.method == "POST":
            require_csrf(request)


class CsrfView(PublicAuthView):
    @extend_schema(responses=CsrfSerializer)
    def get(self, request):
        return Response({"csrf_token": get_token(request)})


class RegisterView(PublicAuthView):
    throttle_classes = [RegisterThrottle]

    @extend_schema(
        request=RegisterSerializer,
        responses={201: AuthSerializer},
        description="Requires CSRF bootstrap and X-CSRFToken. Returns access JWT and sets an HttpOnly refresh cookie.",
        examples=[
            OpenApiExample(
                "Synthetic registration",
                value={
                    "email": "candidate@example.invalid",
                    "display_name": "Example Candidate",
                    "password": "Example-passphrase-2026",
                },
                request_only=True,
            )
        ],
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh, body = services.register(serializer.validated_data)
        services.revoke_cookie_session(request.COOKIES.get(COOKIE))
        rotate_token(request)
        return token_response(refresh, body, status.HTTP_201_CREATED)


class LoginView(PublicAuthView):
    throttle_classes = [LoginIPThrottle, LoginAccountThrottle]

    @extend_schema(
        request=LoginSerializer,
        responses=AuthSerializer,
        description="Sign in with email and password; requires a valid CSRF token.",
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh, body = services.login(**serializer.validated_data)
        services.revoke_cookie_session(request.COOKIES.get(COOKIE))
        rotate_token(request)
        return token_response(refresh, body)


class RefreshView(PublicAuthView):
    throttle_classes = [RefreshThrottle, RefreshSessionThrottle]

    @extend_schema(
        request=EmptySerializer,
        responses=AuthSerializer,
        description="Rotate the HttpOnly refresh cookie. Replayed refresh tokens revoke their session. Requires CSRF.",
    )
    def post(self, request):
        EmptySerializer(data=request.data).is_valid(raise_exception=True)
        refresh, body = services.rotate(request.COOKIES.get(COOKIE))
        return token_response(refresh, body)

    def handle_exception(self, exc):
        response = super().handle_exception(exc)
        return clear_cookie(response) if isinstance(exc, AuthenticationFailed) else response


class LogoutView(PublicAuthView):
    @extend_schema(request=EmptySerializer, responses={204: None})
    def post(self, request):
        EmptySerializer(data=request.data).is_valid(raise_exception=True)
        # Also revoke the bearer session if the browser lost its refresh cookie.
        try:
            credentials = SessionJWTAuthentication().authenticate(request)
        except AuthenticationFailed:
            credentials = None
        if credentials:
            user, token = credentials
            services.revoke_session(user.pk, token["sid"])
        services.revoke_cookie_session(request.COOKIES.get(COOKIE))
        return clear_cookie(Response(status=204))


class MeView(APIView):
    def get_throttles(self):
        return [SensitiveThrottle()] if self.request.method == "DELETE" else super().get_throttles()

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    @extend_schema(request=UserSerializer, responses=UserSerializer)
    @transaction.atomic
    def patch(self, request):
        user = (
            User.objects.select_for_update().filter(pk=request.user.pk, is_active=True, deletion_pending=False).first()
        )
        if not user:
            raise AuthenticationFailed("Account is unavailable.")
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        if serializer.validated_data.get("ai_advice_opt_in"):
            raise Conflict("AI advice consent is unavailable until the provider feature is enabled.")
        if "ai_advice_opt_in" in serializer.validated_data:
            serializer.save(ai_consent_at=None)
        else:
            serializer.save()
        return Response(serializer.data)

    @extend_schema(request=DeleteAccountSerializer, responses={204: None, 202: None})
    def delete(self, request):
        require_csrf(request)
        serializer = DeleteAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        removed = services.delete_account(request.user.pk, **serializer.validated_data)
        return clear_cookie(Response(status=204 if removed else 202))


class PasswordView(APIView):
    throttle_classes = [SensitiveThrottle]

    @extend_schema(request=PasswordSerializer, responses={204: None})
    def post(self, request):
        require_csrf(request)
        serializer = PasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        services.change_password(request.user.pk, **serializer.validated_data)
        return clear_cookie(Response(status=204))
