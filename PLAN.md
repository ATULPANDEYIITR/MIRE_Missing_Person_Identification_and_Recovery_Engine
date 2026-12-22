# MIRE implementation plan

## Purpose

MIRE is a privacy-conscious, local-first tool for recording missing-person reports and sightings, then ranking possible case-to-sighting matches for trained human review. It is a decision-support prototype, not an identity-verification or emergency-response authority.

## Scope and safety boundaries

- Provide a dependency-light Python CLI and SQLite storage for local case and sighting records.
- Validate and normalize all user input; use parameterized SQL and stable opaque record IDs.
- Rank possible matches using disclosed, non-biometric signals: age proximity, location-token overlap, chronology, and non-biometric description overlap.
- Show score components/reasons and require human review. A score must never be treated as proof of identity.
- Do not implement face recognition, biometric identification, public exposure of records, live tracking, or automatic case closure.
- Do not use real missing-person records in tests or examples. The default implementation is local-only and does not provide authentication or database encryption.

## Definition of done

- [ ] Python package and CLI implement case intake, sighting intake, listing, candidate matching, and deliberate deletion.
- [ ] Validation covers required text, length limits, control characters, age bounds, and ISO dates.
- [ ] SQLite uses parameterized statements, foreign keys, indexes, transactions, and restrictive POSIX database-file permissions where supported.
- [ ] Match ranking is deterministic, explainable, bounded to 0–100, and explicitly non-conclusive.
- [ ] Unit and integration tests cover validation, matching, persistence, deletion, and CLI flows.
- [ ] Existing C++17/CMake build remains valid and has a CTest smoke test.
- [ ] CI runs the Python suite and C++ build/test on supported Python versions.
- [ ] README, architecture, security, changelog, environment example, and ignore rules explain setup, configuration, limits, and operations.
- [ ] PLAN.md and PROGRESS.md accurately record completion and remaining production gates.
- [ ] No secrets or real personal records are committed; no external service or paid dependency is introduced.
- [ ] Remote default branch contains the verified changes and CI configuration.

## Prioritized milestones

1. **P0 — Scope and safeguards:** document local-only processing, non-biometric matching, human review, and privacy limits.
2. **P1 — Core workflow:** implement validated case/sighting models, SQLite repository, explainable matching, CLI commands, and deletion.
3. **P2 — Verification:** add unit/integration coverage, preserve C++17 build, and run local test/build checks.
4. **P3 — Delivery:** add CI and complete user/security/architecture documentation.
5. **P4 — Production gate (not claimable by this prototype):** before real-world deployment, require jurisdiction-specific legal/privacy review, authenticated role-based access, encryption at rest and in transit, key management, audited access, retention/deletion policy, incident response, operational ownership, independent security testing, and validated human-review procedures.
