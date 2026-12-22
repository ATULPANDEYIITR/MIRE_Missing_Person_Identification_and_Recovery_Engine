"""SQLite persistence for local MIRE case and sighting records."""

from __future__ import annotations

import math
import os
import sqlite3
import stat
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .errors import NotFoundError, ValidationError
from .matching import score_candidate
from .models import validate_case_input, validate_sighting_input

SCHEMA_VERSION = 1


class Store:
    """Small SQLite repository for a single local operating-system account."""

    def __init__(self, database_path: str | os.PathLike[str]) -> None:
        self.database_path = Path(database_path).expanduser()
        self.database_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._prepare_database_file()
        self._initialize()

    def _prepare_database_file(self) -> None:
        """Create or restrict the database before SQLite writes schema data."""
        try:
            metadata = self.database_path.lstat()
        except FileNotFoundError:
            flags = os.O_CREAT | os.O_EXCL | os.O_RDWR
            try:
                descriptor = os.open(self.database_path, flags, 0o600)
            except FileExistsError:
                metadata = self.database_path.lstat()
            else:
                os.close(descriptor)
                return

        if stat.S_ISLNK(metadata.st_mode):
            raise OSError("Database path must not be a symbolic link.")
        if not stat.S_ISREG(metadata.st_mode):
            raise OSError("Database path must refer to a regular file.")
        if os.name == "posix":
            # Restrict an existing database before opening it through SQLite.
            os.chmod(self.database_path, 0o600, follow_symlinks=False)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        connection.execute("PRAGMA secure_delete = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connection() as connection:
            current_version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            if current_version > SCHEMA_VERSION:
                raise sqlite3.DatabaseError(
                    f"Database schema version {current_version} is newer than supported "
                    f"version {SCHEMA_VERSION}. Upgrade MIRE before opening this database."
                )
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS cases (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    age INTEGER CHECK (age IS NULL OR (age >= 0 AND age <= 120)),
                    last_seen_date TEXT NOT NULL,
                    last_seen_location TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sightings (
                    id TEXT PRIMARY KEY,
                    sighted_at TEXT NOT NULL,
                    location TEXT NOT NULL,
                    observed_age INTEGER CHECK (
                        observed_age IS NULL OR (observed_age >= 0 AND observed_age <= 120)
                    ),
                    description TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_cases_last_seen_date
                    ON cases(last_seen_date);
                CREATE INDEX IF NOT EXISTS idx_sightings_sighted_at
                    ON sightings(sighted_at);
                """
            )
            if current_version == 0:
                connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    @staticmethod
    def _row(row: sqlite3.Row | None) -> dict[str, Any] | None:
        return dict(row) if row is not None else None

    def create_case(
        self,
        *,
        name: Any,
        age: Any,
        last_seen_date: Any,
        last_seen_location: Any,
        description: Any = "",
    ) -> dict[str, Any]:
        data = validate_case_input(
            name=name,
            age=age,
            last_seen_date=last_seen_date,
            last_seen_location=last_seen_location,
            description=description,
        )
        record = {"id": str(uuid.uuid4()), **data, "created_at": self._now()}
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO cases
                   (id, name, age, last_seen_date, last_seen_location, description, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    record["id"], record["name"], record["age"],
                    record["last_seen_date"], record["last_seen_location"],
                    record["description"], record["created_at"],
                ),
            )
        return record

    def add_sighting(
        self,
        *,
        sighted_at: Any,
        location: Any,
        observed_age: Any = None,
        description: Any = "",
    ) -> dict[str, Any]:
        data = validate_sighting_input(
            sighted_at=sighted_at,
            location=location,
            observed_age=observed_age,
            description=description,
        )
        record = {"id": str(uuid.uuid4()), **data, "created_at": self._now()}
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO sightings
                   (id, sighted_at, location, observed_age, description, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    record["id"], record["sighted_at"], record["location"],
                    record["observed_age"], record["description"], record["created_at"],
                ),
            )
        return record

    def get_case(self, case_id: str) -> dict[str, Any]:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM cases WHERE id = ?", (case_id,)
            ).fetchone()
        record = self._row(row)
        if record is None:
            raise NotFoundError("Case reference was not found.")
        return record

    def list_cases(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM cases ORDER BY created_at DESC, id"
            ).fetchall()
        return [dict(row) for row in rows]

    def list_sightings(self) -> list[dict[str, Any]]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM sightings ORDER BY sighted_at DESC, id"
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_case(self, case_id: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM cases WHERE id = ?", (case_id,))
        return cursor.rowcount == 1

    def delete_sighting(self, sighting_id: str) -> bool:
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM sightings WHERE id = ?", (sighting_id,)
            )
        return cursor.rowcount == 1

    def diagnostics(self) -> dict[str, Any]:
        """Return non-sensitive database integrity and filesystem diagnostics."""
        with self._connection() as connection:
            integrity = str(connection.execute("PRAGMA quick_check").fetchone()[0])
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])

        report: dict[str, Any] = {
            "integrity": integrity,
            "schema_version": version,
            "permissions_assessed": os.name == "posix",
            "database_private": None,
            "database_mode": None,
            "directory_private": None,
            "directory_mode": None,
        }
        if os.name == "posix":
            database_mode = stat.S_IMODE(self.database_path.lstat().st_mode)
            directory_mode = stat.S_IMODE(self.database_path.parent.stat().st_mode)
            report.update(
                database_private=(database_mode & 0o077) == 0,
                database_mode=f"{database_mode:04o}",
                directory_private=(directory_mode & 0o077) == 0,
                directory_mode=f"{directory_mode:04o}",
            )
        return report

    def match_case(
        self, case_id: str, *, minimum_score: float = 0
    ) -> list[dict[str, Any]]:
        if isinstance(minimum_score, bool) or not isinstance(minimum_score, (int, float)):
            raise ValidationError("Minimum score must be a finite number between 0 and 100.")
        try:
            normalized_minimum = float(minimum_score)
        except (OverflowError, ValueError):
            raise ValidationError(
                "Minimum score must be a finite number between 0 and 100."
            ) from None
        if not math.isfinite(normalized_minimum) or not 0 <= normalized_minimum <= 100:
            raise ValidationError("Minimum score must be a finite number between 0 and 100.")

        case = self.get_case(case_id)
        sightings = self.list_sightings()
        results: list[dict[str, Any]] = []
        for sighting in sightings:
            assessment = score_candidate(case, sighting)
            if assessment["score"] >= normalized_minimum:
                results.append(
                    {
                        "sighting_id": sighting["id"],
                        "sighted_at": sighting["sighted_at"],
                        "location": sighting["location"],
                        "score": assessment["score"],
                        "components": assessment["components"],
                        "coverage_percent": assessment["coverage_percent"],
                        "available_signals": assessment["available_signals"],
                        "missing_signals": assessment["missing_signals"],
                        "reasons": assessment["reasons"],
                        "review_required": True,
                    }
                )
        return sorted(results, key=lambda item: (-item["score"], item["sighted_at"]))
