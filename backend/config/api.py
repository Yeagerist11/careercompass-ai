import logging
import uuid
from collections.abc import Mapping

from django.db import OperationalError
from rest_framework import serializers, status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import exception_handler


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The requested change conflicts with current data."
    default_code = "conflict"


class PreconditionRequired(APIException):
    status_code = 428
    default_detail = "The current profile revision is required."
    default_code = "revision_required"


class StrictInputMixin:
    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            allowed = {name for name, field in self.fields.items() if not field.read_only}
            unknown = set(data) - allowed
            if unknown:
                raise ValidationError({name: ["This field is not writable."] for name in sorted(unknown)})
        return super().to_internal_value(data)


class StrictSerializer(StrictInputMixin, serializers.Serializer):
    pass


class StrictModelSerializer(StrictInputMixin, serializers.ModelSerializer):
    pass


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


def structured_exception_handler(exc, context):
    response = exception_handler(exc, context)
    request_id = str(uuid.uuid4())
    if response is None:
        if isinstance(exc, OperationalError):
            response = Response(status=503)
            code, message = "temporarily_unavailable", "Please try again shortly."
        else:
            logging.getLogger(__name__).error("Unhandled API error, request_id=%s", request_id)
            response = Response(status=500)
            code, message = "server_error", "An unexpected error occurred."
        fields = {}
    elif isinstance(exc, ValidationError):
        code, message = "validation_error", "Please correct the highlighted fields."
        fields = (
            {
                key: [str(item) for item in (value if isinstance(value, list) else [value])]
                for key, value in response.data.items()
            }
            if isinstance(response.data, dict)
            else {"non_field_errors": [str(response.data)]}
        )
    else:
        code = getattr(exc, "default_code", "request_error")
        detail = response.data.get("detail") if isinstance(response.data, dict) else None
        message, fields = str(detail or "The request could not be completed."), {}
    response.data = {"error": {"code": code, "message": message, "fields": fields}, "request_id": request_id}
    return response


class PrivateApiCacheMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith("/api/v1/"):
            response["Cache-Control"] = "no-store"
        return response
