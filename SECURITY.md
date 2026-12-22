# Security policy

## Scope

MIRE 0.2 is a local-first prototype for synthetic-data evaluation. It is not approved for storing, transmitting, or processing real missing-person or sighting records.

## Current protections

- No network service or third-party runtime dependency.
- Input validation, bounded text fields, control-character and selected directional-formatting-control rejection, and age/date validation.
- Parameterized SQLite statements, transaction rollback, schema version tracking, and SQLite `quick_check` diagnostics.
- New database files are created with owner-only POSIX permissions before SQLite initializes them; existing database files are restricted before SQLite opens them. Symbolic-link database paths are rejected.
- SQLite secure-delete behavior is enabled on connections. This is not encryption or guaranteed secure erasure from backups, journals, flash storage, or snapshots.
- Local database files and SQLite journal/WAL/SHM files are excluded from version control by default.
- Candidate ranking is advisory and never verifies identity or closes a case. The software does not accept images or run biometric analysis. Age is used as an explicit operator-entered signal; free-text descriptions must be limited to non-sensitive clothing, belongings, and observable context. The application cannot semantically enforce this description policy.

## Known gaps

The application does not provide user authentication, authorization, encryption at rest, managed key storage, encrypted backup, tamper-evident audit logs, retention automation, incident response, or multi-user concurrency controls. SQLite file permissions do not protect against administrators, malware, backups, snapshots, or other access under the same operating-system account. The application does not configure or assess Windows ACLs. Parent-directory permissions still require operator review.

## Reporting

Do not submit real personal information in public issues. Report security concerns privately to the repository owner through an appropriate private channel. Include reproducible technical details without real-person data.

## Before operational use

Complete the production gates in `PLAN.md`, including jurisdiction-specific privacy/legal review, threat modelling, access controls, encryption and key management, audit and retention policy, independent testing, incident response, and trained human-review procedures.
