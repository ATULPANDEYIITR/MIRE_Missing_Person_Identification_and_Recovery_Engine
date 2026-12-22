# Architecture

## Runtime shape

MIRE 0.1 is a local command-line application. The Python package owns input validation, SQLite persistence, candidate scoring, and command handling. The existing C++ target is retained as a compiler/build smoke test; it is not a second implementation of the case workflow.

## Data flow

1. An operator records a case using `add-case`.
2. An authorized operator records an observation using `add-sighting`.
3. `match` compares one case with locally stored observations.
4. MIRE returns bounded scores and the component reasons used to calculate them. An authorized human must independently assess every candidate.
5. Operators can list or explicitly delete records by their opaque UUID reference.

## Matching signals

The score is a transparent heuristic, not a probability:

| Signal | Maximum points | Method |
| --- | ---: | --- |
| Age proximity | 25 | Exact, within two years, or within five years |
| Location text overlap | 30 | Jaccard overlap of normalized word tokens |
| Chronology | 10 | Whether and how soon the observation follows the last-seen date |
| Description overlap | 35 | Jaccard overlap of normalized word tokens |

Names are not used as a matching signal. Age is an explicit, operator-entered coarse signal. MIRE does not accept images or run face recognition, biometric analysis, medical inference, or other identity inference. Description fields are free text, so operators must restrict them to non-sensitive clothing, carried items, and observable context; the software cannot semantically enforce that policy. Scores are not calibrated probabilities and may be wrong or biased by incomplete records.

## Persistence

SQLite stores cases and observations separately. Queries use bound parameters, foreign-key enforcement is enabled, indexes support date ordering, and transaction rollback is automatic on failure. On POSIX filesystems, MIRE attempts to set the database file mode to owner read/write (`0600`). Host permissions, backups, storage encryption, and access to the machine remain the operator's responsibility.

## Configuration

Set `MIRE_DB_PATH` or pass `--db` before the command. The default database file is `mire.sqlite3` in the current working directory. `.env.example` is a reference template only; the application does not parse `.env` files.

## Operational boundaries

The application has no network listener, user authentication, role model, encryption at rest, key management, tamper-evident audit log, retention scheduler, or deployment target. Do not store real missing-person records or operate this tool as an official recovery system until the production gates in `PLAN.md` are completed and independently reviewed.
