# Architecture

## Runtime shape

MIRE 0.2 is a local command-line application. The Python package owns input validation, SQLite persistence, candidate scoring, database diagnostics, and command handling. The existing C++ target is retained as a compiler/build smoke test; it is not a second implementation of the case workflow.

## Data flow

1. An operator records a case using `add-case`.
2. An authorized operator records an observation using `add-sighting`.
3. `match` compares one case with locally stored observations.
4. MIRE returns bounded scores, signal coverage, and component reasons. An authorized human must independently assess every candidate.
5. Operators can list or explicitly delete records by their opaque UUID reference.
6. `doctor` checks the SQLite quick-check result, schema version, and POSIX database/parent-directory permission bits where supported.

## Matching signals

The score is a transparent heuristic, not a probability:

| Signal | Maximum points | Method |
| --- | ---: | --- |
| Age proximity | 25 | Exact, within two years, or within five years |
| Location text overlap | 30 | Jaccard overlap of normalized word tokens |
| Chronology | 10 | Whether and how soon the observation follows the last-seen date |
| Description overlap | 35 | Jaccard overlap of normalized word tokens |

The raw score adds awarded points from available signals. Signal coverage sums the weights for signals with comparable values. It shows how much input was available, not a confidence estimate. Missing optional age or description values are reported. Names are not used as a matching signal. Age is an explicit, operator-entered coarse signal. MIRE does not accept images or run face recognition, biometric analysis, medical inference, or other identity inference. Description fields are free text, so operators must restrict them to non-sensitive clothing, carried items, and observable context; the software cannot semantically enforce that policy. Scores are not calibrated probabilities and may be wrong or biased by incomplete records.

## Persistence

SQLite stores cases and observations separately. Queries use bound parameters, foreign-key enforcement is enabled, secure-delete behavior is enabled on connections, indexes support date ordering, and transaction rollback is automatic on failure. Schema version 1 is recorded through `PRAGMA user_version`; databases created by newer unsupported schema versions are rejected. `doctor` uses `PRAGMA quick_check` to inspect database integrity.

On POSIX filesystems, MIRE creates the database file with mode `0600` before SQLite schema initialization and restricts existing database files before opening them. A symlink or non-regular database path is rejected. New parent directories are created with mode `0700`. Existing parent-directory permissions should be reviewed with `doctor`. This is not encryption; it does not secure database backups, snapshots, storage media, or access by privileged processes. Windows ACLs are not modified or evaluated by this application.

## Configuration

Set `MIRE_DB_PATH` or pass `--db` before the command. The default database file is `mire.sqlite3` in the current working directory. `.env.example` is a reference template only; the application does not parse `.env` files.

## Operational boundaries

The application has no network listener, user authentication, role model, encryption at rest, key management, tamper-evident audit log, retention scheduler, or deployment target. Do not store real missing-person records or operate this tool as an official recovery system until the production gates in `PLAN.md` are completed and independently reviewed.
