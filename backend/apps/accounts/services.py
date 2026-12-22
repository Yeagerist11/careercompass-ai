import hashlib
from datetime import UTC, datetime
from uuid import UUID, uuid4

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from config.api import Conflict

from .models import AuthSession, User
from .serializers import UserSerializer, validate_new_password


def jti_digest(value):
    return hashlib.sha256(str(value).encode()).hexdigest()


def refresh_cookie_token(raw):
    if not raw or len(raw) > 4096:
        raise AuthenticationFailed("Session has expired or been revoked.")
    try:
        token = RefreshToken(raw)
        UUID(str(token["sid"]))
        UUID(str(token["user_id"]))
        return token
    except (TokenError, KeyError, ValueError, TypeError):
        raise AuthenticationFailed("Session has expired or been revoked.") from None


def session_tokens(user, session_id, expires_at=None):
    refresh = RefreshToken.for_user(user)
    refresh["sid"] = str(session_id)
    if expires_at is not None:
        refresh["exp"] = int(expires_at.timestamp())
    access = refresh.access_token
    access["exp"] = min(access["exp"], refresh["exp"])
    return refresh, {
        "user": UserSerializer(user).data,
        "access": str(access),
        "expires_in": max(0, access["exp"] - int(timezone.now().timestamp())),
    }


def issue_session(user):
    session_id = uuid4()
    refresh, body = session_tokens(user, session_id)
    AuthSession.objects.create(
        id=session_id,
        user=user,
        refresh_jti_hash=jti_digest(refresh["jti"]),
        expires_at=datetime.fromtimestamp(refresh["exp"], UTC),
    )
    return refresh, body


def register(data):
    try:
        with transaction.atomic():
            user = User.objects.create_user(**data)
            return issue_session(user)
    except IntegrityError:
        raise Conflict("An account with this email already exists.") from None


@transaction.atomic
def login(email, password):
    user = User.objects.select_for_update().filter(email=email).first()
    if user is None:
        # Perform equivalent hashing work for unknown accounts.
        User().set_password(password)
        raise AuthenticationFailed("Invalid email or password.")
    if not user.check_password(password) or not user.is_active or user.deletion_pending:
        raise AuthenticationFailed("Invalid email or password.")
    user.last_login = timezone.now()
    user.save(update_fields=["last_login", "updated_at"])
    return issue_session(user)


def rotate(raw):
    token = refresh_cookie_token(raw)
    result = None
    with transaction.atomic():
        user = (
            User.objects.select_for_update().filter(pk=token["user_id"], is_active=True, deletion_pending=False).first()
        )
        session = (
            AuthSession.objects.select_for_update()
            .filter(pk=token["sid"], user=user, revoked_at__isnull=True, expires_at__gt=timezone.now())
            .first()
            if user
            else None
        )
        if session:
            old_digest = jti_digest(token["jti"])
            if session.refresh_jti_hash == old_digest:
                refresh, body = session_tokens(user, session.id, session.expires_at)
                if AuthSession.objects.filter(
                    pk=session.id, refresh_jti_hash=old_digest, revoked_at__isnull=True
                ).update(refresh_jti_hash=jti_digest(refresh["jti"]), updated_at=timezone.now()):
                    result = refresh, body
            if result is None:
                AuthSession.objects.filter(pk=session.id, revoked_at__isnull=True).update(
                    revoked_at=timezone.now(), updated_at=timezone.now()
                )
    # Raise only after committing replay revocation.
    if result is None:
        raise AuthenticationFailed("Session has expired or been revoked.")
    return result


def revoke_cookie_session(raw):
    try:
        token = refresh_cookie_token(raw)
    except AuthenticationFailed:
        return
    revoke_session(token["user_id"], token["sid"])


def revoke_session(user_id, session_id):
    AuthSession.objects.filter(pk=session_id, user_id=user_id, revoked_at__isnull=True).update(
        revoked_at=timezone.now(), updated_at=timezone.now()
    )


def locked_active_user(user_id):
    user = User.objects.select_for_update().filter(pk=user_id, is_active=True, deletion_pending=False).first()
    if not user:
        raise AuthenticationFailed("Account is unavailable.")
    return user


@transaction.atomic
def change_password(user_id, current_password, new_password):
    user = locked_active_user(user_id)
    if not user.check_password(current_password):
        raise ValidationError({"current_password": ["Incorrect password."]})
    validate_new_password(new_password, user, "new_password")
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    user.auth_sessions.filter(revoked_at__isnull=True).update(revoked_at=timezone.now(), updated_at=timezone.now())


def delete_account(user_id, password):
    from apps.resumes.models import ResumeStatus
    from apps.resumes.services import finish_account_delete, recover_expired

    with transaction.atomic():
        user = locked_active_user(user_id)
        if not user.check_password(password):
            raise ValidationError({"password": ["Incorrect password."]})
        recover_expired()
        from apps.resumes.models import Resume

        if Resume.objects.filter(profile__user=user, status=ResumeStatus.EXTRACTING).exists():
            raise Conflict("Wait for resume extraction before deleting your account.")
        user.deletion_pending = True
        user.is_active = False
        user.save(update_fields=["deletion_pending", "is_active", "updated_at"])
        user.auth_sessions.filter(revoked_at__isnull=True).update(revoked_at=timezone.now())
    return finish_account_delete(user_id)
