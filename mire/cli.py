"""Command-line interface for the local MIRE demonstrator."""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from typing import Sequence

from . import __version__
from .errors import MireError
from .storage import Store


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mire",
        description=(
            "Local missing-person case and sighting triage; "
            "candidate results require human review."
        ),
    )
    parser.add_argument("--db", help="SQLite database path (or set MIRE_DB_PATH).")
    parser.add_argument("--version", action="version", version=f"MIRE {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    case = commands.add_parser("add-case", help="Record a missing-person case.")
    case.add_argument("--name", required=True)
    case.add_argument("--age", type=int)
    case.add_argument("--last-seen-date", required=True)
    case.add_argument("--last-seen-location", required=True)
    case.add_argument("--description", default="")

    sighting = commands.add_parser("add-sighting", help="Record an observation for review.")
    sighting.add_argument("--sighted-at", required=True)
    sighting.add_argument("--location", required=True)
    sighting.add_argument("--observed-age", type=int)
    sighting.add_argument("--description", default="")

    commands.add_parser("list-cases", help="List locally stored case references.")
    commands.add_parser("list-sightings", help="List locally stored sighting references.")
    commands.add_parser("doctor", help="Check SQLite integrity and local file permissions.")

    match = commands.add_parser("match", help="Rank possible sightings for one case.")
    match.add_argument("--case-id", required=True)
    match.add_argument("--min-score", type=float, default=0.0)

    delete_case = commands.add_parser("delete-case", help="Delete a case by reference.")
    delete_case.add_argument("--case-id", required=True)
    delete_case.add_argument("--confirm", action="store_true", help="Confirm permanent deletion.")

    delete_sighting = commands.add_parser("delete-sighting", help="Delete a sighting by reference.")
    delete_sighting.add_argument("--sighting-id", required=True)
    delete_sighting.add_argument("--confirm", action="store_true", help="Confirm permanent deletion.")
    return parser


def _run_doctor(store: Store) -> int:
    report = store.diagnostics()
    print(f"SQLite integrity: {report['integrity']}")
    print(f"Schema version: {report['schema_version']}")
    if report["permissions_assessed"]:
        print(
            f"Database file permissions: {report['database_mode']} "
            f"({'restricted' if report['database_private'] else 'WARNING'})"
        )
        print(
            f"Parent directory permissions: {report['directory_mode']} "
            f"({'restricted' if report['directory_private'] else 'review recommended'})"
        )
    else:
        print("Filesystem permissions: not assessed; review the operating-system ACLs.")

    print("Operational status: prototype only; not approved for real-person records.")
    if report["integrity"] != "ok" or report["database_private"] is False:
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    database_path = args.db or os.environ.get("MIRE_DB_PATH") or "mire.sqlite3"

    try:
        store = Store(database_path)
        if args.command == "add-case":
            record = store.create_case(
                name=args.name,
                age=args.age,
                last_seen_date=args.last_seen_date,
                last_seen_location=args.last_seen_location,
                description=args.description,
            )
            print(f"Case recorded. Reference: {record['id']}")
        elif args.command == "add-sighting":
            record = store.add_sighting(
                sighted_at=args.sighted_at,
                location=args.location,
                observed_age=args.observed_age,
                description=args.description,
            )
            print(f"Sighting recorded. Reference: {record['id']}")
        elif args.command == "list-cases":
            records = store.list_cases()
            if not records:
                print("No cases recorded.")
            for record in records:
                age = "unknown" if record["age"] is None else record["age"]
                print(
                    f"{record['id']} | {record['name']} | age {age} | "
                    f"last seen {record['last_seen_date']} | {record['last_seen_location']}"
                )
        elif args.command == "list-sightings":
            records = store.list_sightings()
            if not records:
                print("No sightings recorded.")
            for record in records:
                age = "unknown" if record["observed_age"] is None else record["observed_age"]
                print(
                    f"{record['id']} | {record['sighted_at']} | age {age} | {record['location']}"
                )
        elif args.command == "doctor":
            return _run_doctor(store)
        elif args.command == "match":
            results = store.match_case(args.case_id, minimum_score=args.min_score)
            if not results:
                print("No candidates met the requested score threshold.")
            for result in results:
                print(
                    f"Candidate {result['sighting_id']} | score {result['score']}/100 | "
                    f"signal coverage {result['coverage_percent']}% | "
                    f"{result['sighted_at']} | {result['location']}"
                )
                for reason in result["reasons"]:
                    print(f"  - {reason}")
            print("Human review required. A score is not proof of identity.")
        elif args.command == "delete-case":
            if not args.confirm:
                raise MireError("Deletion not performed. Pass --confirm to proceed.")
            if not store.delete_case(args.case_id):
                raise MireError("Case reference was not found.")
            print("Case deleted.")
        elif args.command == "delete-sighting":
            if not args.confirm:
                raise MireError("Deletion not performed. Pass --confirm to proceed.")
            if not store.delete_sighting(args.sighting_id):
                raise MireError("Sighting reference was not found.")
            print("Sighting deleted.")
        return 0
    except (MireError, sqlite3.Error, OSError) as exc:
        print(f"mire: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
