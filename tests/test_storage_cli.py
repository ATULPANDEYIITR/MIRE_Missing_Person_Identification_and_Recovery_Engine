from __future__ import annotations

import contextlib
import io
import math
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from mire.cli import main
from mire.errors import NotFoundError, ValidationError
from mire.storage import SCHEMA_VERSION, Store


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "mire.sqlite3"
        self.store = Store(self.database)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_list_and_match_records(self) -> None:
        case = self.store.create_case(
            name="Synthetic Example", age=26, last_seen_date="2026-01-01",
            last_seen_location="Central Delhi", description="red coat blue bag",
        )
        sighting = self.store.add_sighting(
            sighted_at="2026-01-02", location="Central Delhi",
            observed_age=27, description="red coat blue bag",
        )
        self.assertEqual(len(self.store.list_cases()), 1)
        self.assertEqual(len(self.store.list_sightings()), 1)
        matches = self.store.match_case(case["id"], minimum_score=1)
        self.assertEqual(matches[0]["sighting_id"], sighting["id"])
        self.assertTrue(matches[0]["review_required"])
        self.assertEqual(matches[0]["coverage_percent"], 100)

    def test_invalid_input_is_not_persisted(self) -> None:
        with self.assertRaises(ValidationError):
            self.store.create_case(
                name="", age=20, last_seen_date="2026-01-01",
                last_seen_location="Delhi",
            )
        self.assertEqual(self.store.list_cases(), [])

    def test_delete_records(self) -> None:
        case = self.store.create_case(
            name="Synthetic Example", age=None, last_seen_date="2026-01-01",
            last_seen_location="Delhi",
        )
        sighting = self.store.add_sighting(
            sighted_at="2026-01-02", location="Delhi",
        )
        self.assertTrue(self.store.delete_case(case["id"]))
        self.assertTrue(self.store.delete_sighting(sighting["id"]))
        self.assertFalse(self.store.delete_case(case["id"]))
        self.assertEqual(self.store.list_cases(), [])
        self.assertEqual(self.store.list_sightings(), [])

    def test_sql_like_text_is_stored_as_data(self) -> None:
        unusual_name = "Case'); DROP TABLE cases; --"
        record = self.store.create_case(
            name=unusual_name, age=None, last_seen_date="2026-01-01",
            last_seen_location="Delhi",
        )
        self.assertEqual(self.store.get_case(record["id"])["name"], unusual_name)
        self.assertEqual(len(self.store.list_cases()), 1)

    def test_unknown_case_raises_not_found(self) -> None:
        with self.assertRaises(NotFoundError):
            self.store.match_case("unknown-reference")

    def test_schema_version_and_integrity_are_reported(self) -> None:
        report = self.store.diagnostics()
        self.assertEqual(report["schema_version"], SCHEMA_VERSION)
        self.assertEqual(report["integrity"], "ok")

    def test_secure_delete_is_enabled_on_connections(self) -> None:
        with self.store._connection() as connection:
            enabled = connection.execute("PRAGMA secure_delete").fetchone()[0]
        self.assertEqual(enabled, 1)

    def test_existing_database_is_restricted_before_use(self) -> None:
        existing = Path(self.temp_dir.name) / "existing.sqlite3"
        existing.touch()
        if os.name == "posix":
            existing.chmod(0o644)
        Store(existing)
        if os.name == "posix":
            self.assertEqual(existing.stat().st_mode & 0o777, 0o600)

    def test_newer_database_schema_is_rejected(self) -> None:
        newer = Path(self.temp_dir.name) / "newer.sqlite3"
        connection = sqlite3.connect(newer)
        try:
            connection.execute("PRAGMA user_version = 999")
        finally:
            connection.close()
        with self.assertRaisesRegex(sqlite3.DatabaseError, "newer than supported"):
            Store(newer)

    def test_minimum_score_rejects_nan_and_boolean(self) -> None:
        for bad_value in (math.nan, math.inf, -math.inf, True, -1, 101, 10**10000):
            with self.subTest(value=bad_value):
                with self.assertRaises(ValidationError):
                    self.store.match_case("unknown", minimum_score=bad_value)

    @unittest.skipUnless(os.name == "posix", "POSIX permission check")
    def test_database_file_is_owner_only(self) -> None:
        self.assertEqual(self.database.stat().st_mode & 0o777, 0o600)

    @unittest.skipUnless(os.name == "posix", "POSIX symbolic-link check")
    def test_database_symbolic_link_is_rejected(self) -> None:
        target = Path(self.temp_dir.name) / "target.sqlite3"
        target.write_bytes(b"not a database")
        link = Path(self.temp_dir.name) / "link.sqlite3"
        link.symlink_to(target)
        with self.assertRaisesRegex(OSError, "symbolic link"):
            Store(link)
        self.assertEqual(target.read_bytes(), b"not a database")


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = str(Path(self.temp_dir.name) / "cli.sqlite3")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def run_cli(self, arguments: list[str]) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = main(["--db", self.database, *arguments])
        return result, stdout.getvalue(), stderr.getvalue()

    def test_cli_case_and_sighting_flow(self) -> None:
        code, output, error = self.run_cli([
            "add-case", "--name", "Synthetic Record", "--age", "32",
            "--last-seen-date", "2026-01-01", "--last-seen-location", "North Delhi",
            "--description", "yellow shirt",
        ])
        self.assertEqual((code, error), (0, ""))
        case_id = output.strip().split(": ", 1)[1]

        code, output, error = self.run_cli([
            "add-sighting", "--sighted-at", "2026-01-02", "--location", "North Delhi",
            "--observed-age", "33", "--description", "yellow shirt",
        ])
        self.assertEqual((code, error), (0, ""))

        code, output, error = self.run_cli(["match", "--case-id", case_id])
        self.assertEqual((code, error), (0, ""))
        self.assertIn("Human review required", output)
        self.assertIn("signal coverage", output)
        self.assertIn("Candidate", output)

    def test_delete_requires_explicit_confirmation(self) -> None:
        record = Store(self.database).create_case(
            name="Synthetic Record", age=None, last_seen_date="2026-01-01",
            last_seen_location="Delhi",
        )
        code, output, error = self.run_cli(["delete-case", "--case-id", record["id"]])
        self.assertEqual(code, 2)
        self.assertIn("--confirm", error)
        self.assertEqual(len(Store(self.database).list_cases()), 1)

    def test_doctor_reports_healthy_synthetic_database(self) -> None:
        code, output, error = self.run_cli(["doctor"])
        self.assertEqual((code, error), (0, ""))
        self.assertIn("SQLite integrity: ok", output)
        self.assertIn("Operational status: prototype only", output)


if __name__ == "__main__":
    unittest.main()
