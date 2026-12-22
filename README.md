# MIRE: Missing Person Identification and Recovery Engine

MIRE is a **local-first case and sighting triage prototype**. It records missing-person cases and observations in a local SQLite database, then ranks possible case-to-sighting candidates using explainable, non-biometric text and chronology signals. Every candidate requires independent human review.

> **Important safety notice:** MIRE 0.1 is not an official missing-person system and is not approved for real-person operational data. It has no user authentication, role-based access, or database encryption. Use synthetic data only until the production gates in `PLAN.md` are completed and independently reviewed. A score is not proof of identity.

## Features

- Record and list missing-person case references.
- Record and list sighting references.
- Rank possible sightings for a selected case with visible score components.
- Delete a case or sighting by its opaque reference, with explicit confirmation.
- Validate text lengths, control characters, age ranges, and ISO calendar dates.
- Store data locally in SQLite using parameterized SQL and transactions.
- Run without third-party runtime packages or network access.

MIRE does not perform face recognition, biometric identification, live tracking, public record searches, automatic identity decisions, or automatic case closure. Names are not a matching signal.

## Requirements

- Python 3.11 or newer.
- CMake 3.20 or newer and a C++17 compiler for the optional C++ build smoke test.
- No third-party Python runtime dependencies.

## Setup

Clone the repository and change into its directory. No package installation is required for local execution:

```bash
python -m mire --help
```

The optional installable CLI entry point can be installed with:

```bash
python -m pip install .
```

This uses the Python packaging build backend. The application runtime itself has no third-party dependencies.

## Configuration

By default, MIRE creates `mire.sqlite3` in the current directory. Set `MIRE_DB_PATH` or pass `--db` before the subcommand to choose another location.

Linux/macOS:

```bash
export MIRE_DB_PATH="$PWD/data/mire.sqlite3"
python -m mire list-cases
```

PowerShell:

```powershell
$env:MIRE_DB_PATH = "$PWD/data/mire.sqlite3"
python -m mire list-cases
```

`.env.example` documents the variable but is not loaded automatically. Ensure the database directory is access-controlled and excluded from backups or repositories that are not approved to hold its contents. MIRE attempts to set the database file to owner-only permissions on POSIX systems; it does not configure Windows ACLs or encrypt the database.

## Usage

Dates must use `YYYY-MM-DD` and cannot be in the future.

Record a case using synthetic data:

```bash
python -m mire --db ./data/mire.sqlite3 add-case \
  --name "Synthetic Example" \
  --age 28 \
  --last-seen-date 2026-01-15 \
  --last-seen-location "Central Delhi" \
  --description "blue jacket, black backpack"
```

Record an observation:

```bash
python -m mire --db ./data/mire.sqlite3 add-sighting \
  --sighted-at 2026-01-16 \
  --location "Central Delhi" \
  --observed-age 29 \
  --description "blue jacket with black backpack"
```

List records:

```bash
python -m mire --db ./data/mire.sqlite3 list-cases
python -m mire --db ./data/mire.sqlite3 list-sightings
```

Rank possible observations for one case using the case UUID printed at intake:

```bash
python -m mire --db ./data/mire.sqlite3 match --case-id YOUR_CASE_UUID --min-score 25
```

The score is a heuristic from 0 to 100, not a confidence probability. Review original information and follow the applicable official process. Never identify, contact, detain, or otherwise act on a person solely because of a MIRE score.

Delete records deliberately:

```bash
python -m mire --db ./data/mire.sqlite3 delete-case --case-id YOUR_CASE_UUID --confirm
python -m mire --db ./data/mire.sqlite3 delete-sighting --sighting-id YOUR_SIGHTING_UUID --confirm
```

## Matching model

| Signal | Maximum points | Description |
| --- | ---: | --- |
| Age proximity | 25 | Exact age, within two years, or within five years |
| Location text overlap | 30 | Jaccard overlap of normalized location tokens |
| Chronology | 10 | Whether the observation date follows the last-seen date and by how long |
| Description overlap | 35 | Jaccard overlap of description tokens |

Age is used as an explicit, operator-entered coarse signal. MIRE does not accept images or run face recognition, biometric analysis, medical inference, or other identity inference. Description fields are free text: operators must restrict them to non-sensitive clothing, carried items, and observable context. Input validation cannot determine whether free text contains sensitive or biometric details. Missing or inaccurate inputs can produce false positives and false negatives. The model has not been validated for operational use.

## Tests and build

Run the Python unit and integration suite using only the standard library:

```bash
python -m unittest discover -s tests -v
```

Run the optional C++17 build smoke test:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

GitHub Actions runs the Python suite on Python 3.11, 3.12, and 3.13, plus the C++17 build and CTest smoke test.

## Architecture

See [docs/architecture.md](docs/architecture.md) for the data flow, scoring model, persistence choices, and operational boundaries. See [PLAN.md](PLAN.md) for milestones and production gates. See [PROGRESS.md](PROGRESS.md) for current completion status.

## Deployment

There is no hosted deployment configuration. MIRE 0.1 is a local CLI and intentionally exposes no network endpoint. Do not deploy it as a public service or use shared cloud storage for its database. A production deployment requires the security and governance controls listed in `PLAN.md` and `SECURITY.md`.

## Troubleshooting

- **`python: No module named mire`**: run the command from the repository root, or install the package with `python -m pip install .`.
- **`Case reference was not found`**: copy the full UUID printed by `add-case`; references are exact.
- **Invalid date**: use a real calendar date in `YYYY-MM-DD` format; future dates are rejected.
- **Database cannot be opened**: check the parent directory exists and the current OS user can read/write it.
- **No candidate appears**: lower `--min-score` to inspect more candidates, while retaining independent human review. A low score does not establish that a sighting is unrelated.

## Project status

This repository contains a working local prototype and automated tests, not a production-ready public recovery service. The production gates are intentionally explicit because real-person case records require security, privacy, legal, and operational controls beyond a local SQLite application.
