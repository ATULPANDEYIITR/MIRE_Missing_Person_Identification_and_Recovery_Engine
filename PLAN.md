# MIRE implementation plan

## Purpose

MIRE is a privacy-conscious, local-first tool for recording missing-person reports and sightings, then ranking possible case-to-sighting matches for trained human review. It is a decision-support prototype, not an identity-verification or emergency-response authority.

## Scope and safety boundaries

- Provide a dependency-light Python CLI and SQLite storage for local case and sighting records.
- Validate and normalize all user input; use parameterized SQL and stable opaque record IDs.
- Rank possible matches using disclosed signals: age proximity, location-token overlap, chronology, and operator-provided description overlap. Description text must be limited to non-sensitive clothing, carried items, and observable context.
- Show score components/reasons and require human review. A score must never be treated as proof of identity.
- Do not implement face recognition, biometric identification, public exposure of records, live tracking, or automatic case closure.
- Do not use real missing-person records in tests or examples. The default implementation is local-only and does not provide authentication or database encryption.

## Definition of done

- [x] Python package and CLI implement case intake, sighting intake, listing, candidate matching, and deliberate deletion.
- [x] Validation covers required text, length limits, control characters, age bounds, and ISO dates.
- [x] SQLite uses parameterized statements, foreign-key enforcement, indexes, transactions, and restrictive POSIX database-file permissions where supported.
- [x] Match ranking is deterministic, explainable, bounded to 0–100, and explicitly non-conclusive.
- [x] Unit and integration tests cover validation, matching, persistence, deletion, and CLI flows (18 tests pass locally).
- [x] Existing C++17/CMake build remains valid and has a CTest smoke test.
- [x] CI workflow is configured for Python 3.11–3.13 and a C++17 build/CTest run; the latest verified workflow run passed.
- [x] README, architecture, security, changelog, environment example, and ignore rules explain setup, configuration, limits, and operations.
- [x] PLAN.md and PROGRESS.md record completed prototype work and remaining production gates.
- [x] No secrets or real personal records were found in the changes; no external service or paid dependency was introduced.
- [x] Verified changes and CI configuration are committed to the remote default branch; GitHub Actions run #2 passed all four jobs.
- [ ] Fresh-clone verification was not possible because the execution environment could not resolve github.com.

## Prioritized milestones

1. **P0 — Scope and safeguards:** complete.
2. **P1 — Core workflow:** complete.
3. **P2 — Verification:** 18 local unit/integration tests and the C++ build/CTest pass.
4. **P3 — Delivery:** implementation, documentation, and remote CI are complete; final progress refresh is being recorded.
5. **P4 — Production gate (not claimable by this prototype):** before real-world deployment, require jurisdiction-specific legal/privacy review, authenticated role-based access, encryption at rest and in transit, key management, audited access, retention/deletion policy, incident response, operational ownership, independent security testing, and validated human-review procedures.

## Remaining environment limitations

- The local container could not clone GitHub because DNS resolution for github.com failed. Remote repository work and verification were performed through the authenticated GitHub connection, but a fresh local clone was not verified.
- The available GitHub connection does not expose tag creation. The `backup-before-agent` branch was created, but no backup or release tag was created.
- Branch-protection metadata could not be read by the integration (403). Fast-forward updates to `main` succeeded.
