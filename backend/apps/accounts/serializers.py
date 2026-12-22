from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from config.api import StrictModelSerializer, StrictSerializer

from .models import User


def validate_new_password(password, user, field="password"):
    try:
        password_validation.validate_password(password, user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError({field: list(exc.messages)}) from None


class UserSerializer(StrictModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "display_name", "ai_advice_opt_in", "ai_consent_at")
        read_only_fields = ("id", "email", "ai_consent_at")


class RegisterSerializer(StrictSerializer):
    email = serializers.EmailField(max_length=254)
    display_name = serializers.CharField(max_length=120)
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    def validate(self, attrs):
        attrs["email"] = attrs["email"].strip().lower()
        validate_new_password(attrs["password"], User(email=attrs["email"], display_name=attrs["display_name"]))
        return attrs


class LoginSerializer(StrictSerializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    def validate_email(self, value):
        return value.strip().lower()


class PasswordSerializer(StrictSerializer):
    current_password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    def validate_new_password(self, value):
        validate_new_password(value, self.context["request"].user, "new_password")
        return value


class DeleteAccountSerializer(StrictSerializer):
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)


class EmptySerializer(StrictSerializer):
    pass


class CsrfSerializer(serializers.Serializer):
    csrf_token = serializers.CharField()


class AuthSerializer(serializers.Serializer):
    user = UserSerializer(read_only=True)
    access = serializers.CharField()
    expires_in = serializers.IntegerField()
