"""SQLite persistence for local MIRE case and sighting records."""

from __future__ import annotations

import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .errors import NotFoundError
from .matching import score_candidate
from .models import validate_case_input, validate_sighting_input


class Store:
    """Small SQLite repository; callers must protect the database file."""

    def __init__(self, database_path: str | os.PathLike[str]) -> None:
        self.database_path = Path(database_path).expanduser()
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()
        if os.name == "posix":
            try:
                self.database_path.chmod(0o600)
            except OSError:
                # File permissions depend on the host filesystem and user rights.
                pass

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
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

    def match_case(self, case_id: str, *, minimum_score: float = 0) -> list[dict[str, Any]]:
        case = self.get_case(case_id)
        sightings = self.list_sightings()
        results: list[dict[str, Any]] = []
        for sighting in sightings:
            assessment = score_candidate(case, sighting)
            if assessment["score"] >= minimum_score:
                results.append(
                    {
                        "sighting_id": sighting["id"],
                        "sighted_at": sighting["sighted_at"],
                        "location": sighting["location"],
                        "score": assessment["score"],
                        "components": assessment["components"],
                        "reasons": assessment["reasons"],
                        "review_required": True,
                    }
                )
        return sorted(results, key=lambda item: (-item["score"], item["sighted_at"]))
