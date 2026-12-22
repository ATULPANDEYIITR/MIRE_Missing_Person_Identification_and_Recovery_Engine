from __future__ import annotations

import unittest
from datetime import date, timedelta

from mire.errors import ValidationError
from mire.matching import score_candidate
from mire.models import validate_case_input, validate_sighting_input


class ValidationTests(unittest.TestCase):
    def test_case_text_is_normalized(self) -> None:
        result = validate_case_input(
            name="  Ada  ", age=30, last_seen_date="2026-01-02",
            last_seen_location="  New Delhi  ", description="  blue jacket  ",
        )
        self.assertEqual(result["name"], "Ada")
        self.assertEqual(result["last_seen_location"], "New Delhi")
        self.assertEqual(result["description"], "blue jacket")

    def test_age_out_of_range_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            validate_case_input(
                name="Ada", age=121, last_seen_date="2026-01-02",
                last_seen_location="New Delhi",
            )

    def test_boolean_is_not_accepted_as_age(self) -> None:
        with self.assertRaises(ValidationError):
            validate_sighting_input(
                sighted_at="2026-01-02", location="New Delhi", observed_age=True,
            )

    def test_control_character_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            validate_case_input(
                name="Ada\nOther", age=None, last_seen_date="2026-01-02",
                last_seen_location="New Delhi",
            )

    def test_directional_formatting_control_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            validate_case_input(
                name="Ada‮Other", age=None, last_seen_date="2026-01-02",
                last_seen_location="New Delhi",
            )

    def test_future_date_is_rejected(self) -> None:
        future = (date.today() + timedelta(days=1)).isoformat()
        with self.assertRaises(ValidationError):
            validate_case_input(
                name="Ada", age=None, last_seen_date=future,
                last_seen_location="New Delhi",
            )

    def test_invalid_calendar_date_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            validate_sighting_input(sighted_at="2026-02-30", location="New Delhi")

    def test_text_length_limit_is_enforced(self) -> None:
        with self.assertRaises(ValidationError):
            validate_case_input(
                name="A" * 121, age=None, last_seen_date="2026-01-02",
                last_seen_location="New Delhi",
            )


class MatchingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.case = {
            "age": 30,
            "last_seen_date": "2026-01-01",
            "last_seen_location": "New Delhi railway station",
            "description": "blue jacket black backpack",
        }

    def test_matching_signals_are_explainable_and_bounded(self) -> None:
        sighting = {
            "observed_age": 31,
            "sighted_at": "2026-01-03",
            "location": "New Delhi railway station",
            "description": "blue jacket with black backpack",
        }
        result = score_candidate(self.case, sighting)
        self.assertGreater(result["score"], 50)
        self.assertLessEqual(result["score"], 100)
        self.assertEqual(result["coverage_percent"], 100)
        self.assertTrue(result["review_required"])
        self.assertTrue(result["reasons"])
        self.assertEqual(sum(result["components"].values()), result["score"])

    def test_observation_before_last_seen_gets_no_chronology_points(self) -> None:
        sighting = {
            "observed_age": None, "sighted_at": "2025-12-31",
            "location": "New Delhi", "description": "",
        }
        result = score_candidate(self.case, sighting)
        self.assertEqual(result["components"]["chronology"], 0)

    def test_all_matching_signals_are_capped_at_one_hundred(self) -> None:
        sighting = {
            "observed_age": 30,
            "sighted_at": "2026-01-01",
            "location": "New Delhi railway station",
            "description": "blue jacket black backpack",
        }
        result = score_candidate(self.case, sighting)
        self.assertEqual(result["score"], 100)
        self.assertEqual(sum(result["components"].values()), 100)

    def test_unrelated_sighting_does_not_get_identity_score(self) -> None:
        sighting = {
            "observed_age": 70, "sighted_at": "2025-12-01",
            "location": "Chennai airport", "description": "green sweater suitcase",
        }
        result = score_candidate(self.case, sighting)
        self.assertEqual(result["score"], 0)
        self.assertTrue(result["review_required"])

    def test_coverage_discloses_missing_optional_signals(self) -> None:
        sighting = {
            "observed_age": None, "sighted_at": "2026-01-02",
            "location": "New Delhi railway station", "description": "",
        }
        result = score_candidate(self.case, sighting)
        self.assertEqual(result["coverage_percent"], 40)
        self.assertEqual(result["missing_signals"], ["age", "description"])
        self.assertTrue(any("coverage: 40%" in reason.lower() for reason in result["reasons"]))


if __name__ == "__main__":
    unittest.main()
