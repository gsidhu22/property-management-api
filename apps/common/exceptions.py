"""Consistent error envelope for every API error response.

All errors are returned as::

    {"error": {"code": "...", "message": "...", "details": {...}}}
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.http import Http404
from rest_framework import exceptions, status
from rest_framework.views import exception_handler


class ConflictError(exceptions.APIException):
    """Raised when a request conflicts with existing state (HTTP 409)."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = "The request conflicts with the current state of the resource."
    default_code = "conflict"

    def __init__(self, detail=None, code=None, details=None):
        super().__init__(detail, code)
        self.extra_details = details


def _message_for(exc, details):
    if isinstance(exc, exceptions.ValidationError):
        return "Invalid input."
    if isinstance(details, dict) and "detail" in details:
        return str(details.pop("detail"))
    if isinstance(details, list) and details:
        return str(details[0])
    return str(details)


def api_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        exc = exceptions.ValidationError(
            exc.message_dict if hasattr(exc, "error_dict") else exc.messages
        )
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    if isinstance(exc, IntegrityError):
        # Safety net for races that slip past serializer-level validation; the
        # database constraint is the source of truth.
        exc = ConflictError("The request conflicts with existing data.")

    response = exception_handler(exc, context)
    if response is None:
        return None

    details = response.data
    code = getattr(exc, "default_code", "error")
    if isinstance(exc, exceptions.APIException):
        codes = exc.get_codes()
        if isinstance(codes, str):
            code = codes

    message = _message_for(exc, details)
    payload = {"code": code, "message": message}
    if isinstance(exc, exceptions.ValidationError):
        payload["details"] = details if isinstance(details, dict) else {"non_field_errors": details}
    elif getattr(exc, "extra_details", None):
        payload["details"] = exc.extra_details
    elif isinstance(details, dict) and details:
        payload["details"] = details

    response.data = {"error": payload}
    return response
