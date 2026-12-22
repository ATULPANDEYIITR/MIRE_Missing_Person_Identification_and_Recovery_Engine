"""Explainable, non-biometric candidate ranking for human review."""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from typing import Any

_WORDS = re.compile(r"[\w]+", flags=re.UNICODE)
_SIGNAL_WEIGHTS = {"age": 25, "location": 30, "chronology": 10, "description": 35}


def _tokens(value: str) -> set[str]:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return {token for token in _WORDS.findall(normalized) if len(token) > 2}


def _overlap(left_tokens: set[str], right_tokens: set[str]) -> float:
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def score_candidate(case: dict[str, Any], sighting: dict[str, Any]) -> dict[str, Any]:
    """Score one case/sighting pair from 0 to 100 with visible components.

    The raw score remains additive and is not a probability. Coverage reports
    the proportion of signal weight that could actually be compared, so a low
    score with missing information is not mistaken for a complete assessment.
    """
    components: dict[str, int] = {name: 0 for name in _SIGNAL_WEIGHTS}
    available: list[str] = []
    missing: list[str] = []
    reasons: list[str] = []

    case_age = case.get("age")
    sighting_age = sighting.get("observed_age")
    if case_age is not None and sighting_age is not None:
        available.append("age")
        difference = abs(int(case_age) - int(sighting_age))
        components["age"] = (
            25 if difference == 0 else 18 if difference <= 2 else 10 if difference <= 5 else 0
        )
        reasons.append(f"Age difference: {difference} year(s) ({components['age']}/25).")
    else:
        missing.append("age")

    case_location = _tokens(str(case.get("last_seen_location", "")))
    sighting_location = _tokens(str(sighting.get("location", "")))
    if case_location and sighting_location:
        available.append("location")
        components["location"] = round(30 * _overlap(case_location, sighting_location))
        reasons.append(f"Location text overlap ({components['location']}/30).")
    else:
        missing.append("location")

    case_date = date.fromisoformat(str(case["last_seen_date"]))
    sighting_date = date.fromisoformat(str(sighting["sighted_at"]))
    days_after_last_seen = (sighting_date - case_date).days
    available.append("chronology")
    if days_after_last_seen >= 0:
        components["chronology"] = (
            10 if days_after_last_seen <= 30
            else 7 if days_after_last_seen <= 180
            else 5 if days_after_last_seen <= 365
            else 2
        )
        reasons.append(
            f"Observation is {days_after_last_seen} day(s) after last seen "
            f"({components['chronology']}/10)."
        )
    else:
        reasons.append("Observation date precedes the recorded last-seen date (0/10).")

    case_description = _tokens(str(case.get("description", "")))
    sighting_description = _tokens(str(sighting.get("description", "")))
    if case_description and sighting_description:
        available.append("description")
        components["description"] = round(
            35 * _overlap(case_description, sighting_description)
        )
        reasons.append(f"Description text overlap ({components['description']}/35).")
    else:
        missing.append("description")

    score = sum(components.values())
    coverage_percent = sum(_SIGNAL_WEIGHTS[name] for name in available)
    if missing:
        reasons.append("Comparison unavailable for: " + ", ".join(missing) + ".")
    reasons.append(f"Signal coverage: {coverage_percent}% of weighted inputs available.")

    return {
        "score": max(0, min(100, score)),
        "components": components,
        "coverage_percent": coverage_percent,
        "available_signals": available,
        "missing_signals": missing,
        "reasons": reasons,
        "review_required": True,
    }
