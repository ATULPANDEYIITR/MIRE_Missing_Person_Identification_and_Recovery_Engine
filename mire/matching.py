"""Explainable, non-biometric candidate ranking for human review."""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from typing import Any

_WORDS = re.compile(r"[\w]+", flags=re.UNICODE)


def _tokens(value: str) -> set[str]:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return {token for token in _WORDS.findall(normalized) if len(token) > 2}


def _overlap(left: str, right: str) -> float:
    left_tokens = _tokens(left)
    right_tokens = _tokens(right)
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens | right_tokens)


def score_candidate(case: dict[str, Any], sighting: dict[str, Any]) -> dict[str, Any]:
    """Score one case/sighting pair from 0 to 100 with visible components.

    The score is a triage aid only. It is not a probability, identity claim,
    or substitute for an authorized human investigation.
    """
    components: dict[str, int] = {
        "age": 0,
        "location": 0,
        "chronology": 0,
        "description": 0,
    }
    reasons: list[str] = []

    case_age = case.get("age")
    sighting_age = sighting.get("observed_age")
    if case_age is not None and sighting_age is not None:
        difference = abs(int(case_age) - int(sighting_age))
        components["age"] = 25 if difference == 0 else 18 if difference <= 2 else 10 if difference <= 5 else 0
        if components["age"]:
            reasons.append(f"Age difference: {difference} year(s) ({components['age']}/25).")

    location_overlap = _overlap(
        str(case.get("last_seen_location", "")), str(sighting.get("location", ""))
    )
    components["location"] = round(30 * location_overlap)
    if components["location"]:
        reasons.append(f"Location text overlap ({components['location']}/30).")

    case_date = date.fromisoformat(str(case["last_seen_date"]))
    sighting_date = date.fromisoformat(str(sighting["sighted_at"]))
    days_after_last_seen = (sighting_date - case_date).days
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

    description_overlap = _overlap(
        str(case.get("description", "")), str(sighting.get("description", ""))
    )
    components["description"] = round(35 * description_overlap)
    if components["description"]:
        reasons.append(
            f"Description text overlap ({components['description']}/35)."
        )

    score = sum(components.values())
    return {
        "score": max(0, min(100, score)),
        "components": components,
        "reasons": reasons or ["Insufficient comparable details; do not infer identity."],
        "review_required": True,
    }
