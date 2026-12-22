import hashlib

from rest_framework.exceptions import AuthenticationFailed
from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle, UserRateThrottle

from .services import refresh_cookie_token


class RegisterThrottle(AnonRateThrottle):
    scope = "register"


class LoginIPThrottle(AnonRateThrottle):
    scope = "login_ip"


class LoginAccountThrottle(SimpleRateThrottle):
    scope = "login_account"

    def get_cache_key(self, request, view):
        email = request.data.get("email") if isinstance(request.data, dict) else None
        if not isinstance(email, str):
            return None
        ident = hashlib.sha256(email.strip().lower().encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": ident}


class RefreshThrottle(AnonRateThrottle):
    scope = "refresh"


class RefreshSessionThrottle(SimpleRateThrottle):
    scope = "refresh_session"

    def get_cache_key(self, request, view):
        try:
            token = refresh_cookie_token(request.COOKIES.get("careercompass_refresh"))
        except AuthenticationFailed:
            return None
        ident = hashlib.sha256(str(token["sid"]).encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": ident}


class SensitiveThrottle(UserRateThrottle):
    scope = "sensitive"
