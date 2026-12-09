"""Shared request parsing and validation helpers."""

import json
from typing import Any


class ValidationError(ValueError):
    """Raised when an API request is invalid."""


class NotFoundError(LookupError):
    """Raised when a requested resource does not exist."""


class ConflictError(ValueError):
    """Raised when a request conflicts with existing data or state."""


def parse_request(request: str, required: tuple[str, ...] = ()) -> dict[str, Any]:
    if not isinstance(request, str):
        raise ValidationError("Request must be a JSON string")
    try:
        payload = json.loads(request)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValidationError("Request contains invalid JSON") from exc
    if not isinstance(payload, dict):
        raise ValidationError("Request JSON must be an object")
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValidationError(f"Missing required field(s): {', '.join(missing)}")
    return payload


def required_text(value: Any, field: str, max_length: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"'{field}' must be a non-empty string")
    value = value.strip()
    if len(value) > max_length:
        raise ValidationError(f"'{field}' cannot exceed {max_length} characters")
    return value


def optional_text(value: Any, field: str, max_length: int) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a string")
    value = value.strip()
    if len(value) > max_length:
        raise ValidationError(f"'{field}' cannot exceed {max_length} characters")
    return value


def json_response(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False)
