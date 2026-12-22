"""Input validation and normalization for MIRE records."""

from __future__ import annotations

import unicodedata
from datetime import date
from typing import Any

from .errors import ValidationError

MAX_NAME_LENGTH = 120
MAX_LOCATION_LENGTH = 160
MAX_DESCRIPTION_LENGTH = 1_000
MAX_AGE = 120


def _clean_text(
    value: Any,
    *,
    field: str,
    maximum: int,
    required: bool,
) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be text.")

    cleaned = unicodedata.normalize("NFKC", value).strip()
    if required and not cleaned:
        raise ValidationError(f"{field} is required.")
    if len(cleaned) > maximum:
        raise ValidationError(f"{field} must be {maximum} characters or fewer.")
    if any(unicodedata.category(character) == "Cc" for character in cleaned):
        raise ValidationError(f"{field} must not contain control characters.")
    return cleaned


def _age(value: Any, *, field: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field} must be a whole number.")
    if not 0 <= value <= MAX_AGE:
        raise ValidationError(f"{field} must be between 0 and {MAX_AGE}.")
    return value


def _iso_date(value: Any, *, field: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{field} must use YYYY-MM-DD format.")
    candidate = value.strip()
    try:
        parsed = date.fromisoformat(candidate)
    except ValueError as exc:
        raise ValidationError(f"{field} must use a valid YYYY-MM-DD date.") from exc
    if parsed.isoformat() != candidate:
        raise ValidationError(f"{field} must use YYYY-MM-DD format.")
    if parsed > date.today():
        raise ValidationError(f"{field} cannot be in the future.")
    return parsed.isoformat()


def validate_case_input(
    *,
    name: Any,
    age: Any,
    last_seen_date: Any,
    last_seen_location: Any,
    description: Any = "",
) -> dict[str, Any]:
    """Return normalized case data or raise ValidationError."""
    return {
        "name": _clean_text(
            name, field="Name", maximum=MAX_NAME_LENGTH, required=True
        ),
        "age": _age(age, field="Age"),
        "last_seen_date": _iso_date(last_seen_date, field="Last-seen date"),
        "last_seen_location": _clean_text(
            last_seen_location,
            field="Last-seen location",
            maximum=MAX_LOCATION_LENGTH,
            required=True,
        ),
        "description": _clean_text(
            description,
            field="Description",
            maximum=MAX_DESCRIPTION_LENGTH,
            required=False,
        ),
    }


def validate_sighting_input(
    *,
    sighted_at: Any,
    location: Any,
    observed_age: Any = None,
    description: Any = "",
) -> dict[str, Any]:
    """Return normalized sighting data or raise ValidationError."""
    return {
        "sighted_at": _iso_date(sighted_at, field="Sighting date"),
        "location": _clean_text(
            location,
            field="Location",
            maximum=MAX_LOCATION_LENGTH,
            required=True,
        ),
        "observed_age": _age(observed_age, field="Observed age"),
        "description": _clean_text(
            description,
            field="Description",
            maximum=MAX_DESCRIPTION_LENGTH,
            required=False,
        ),
    }
