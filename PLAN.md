# MIRE implementation plan

## Purpose

MIRE is a privacy-conscious, local-first tool for recording missing-person reports and sightings, then ranking possible case-to-sighting matches for trained human review. It is a decision-support prototype, not an identity-verification or emergency-response authority.

## Scope and safety boundaries

- Provide a dependency-light Python CLI and SQLite storage for local case and sighting records.
- Validate and normalize user input; use parameterized SQL and stable opaque record IDs.
- Rank possible matches using disclosed signals: age proximity, location-token overlap, chronology, and operator-provided description overlap. Description text must be limited to non-sensitive clothing, carried items, and observable context.
- Show score components, signal coverage, and missing inputs; require human review. Scores and coverage are not identity or confidence claims.
- Do not implement face recognition, biometric identification, public exposure of records, live tracking, or automatic case closure.
- Use synthetic records only. The application does not provide authentication, role-based access, database encryption, managed key storage, or an audited operational process.

## Definition of done

- [x] Python 3.11+ package and CLI implement case intake, sighting intake, listing, candidate matching, deletion, and database diagnostics.
- [x] Validation covers required text, field length, control characters, selected bidirectional formatting controls, age bounds, ISO dates, and finite score thresholds.
- [x] SQLite uses parameterized statements, transactions, foreign-key enforcement, indexes, schema versioning, secure-delete behavior, and integrity diagnostics.
- [x] New POSIX database files are created with owner-only mode before SQLite initialization; existing files are restricted before opening; database symlink paths are rejected.
- [x] Candidate ranking is deterministic, explainable, bounded to 0–100, reports missing signal coverage, and requires human review.
- [x] 28 unit/integration tests cover validation, matching, persistence, deletion, diagnostics, security edge cases, and CLI workflows.
- [x] Existing C++17/CMake target builds and passes CTest.
- [x] Python wheel builds and installs into an isolated target; the installed CLI version/help commands pass locally.
- [x] GitHub Actions matrix passes Python 3.11, 3.12, and 3.13 on Linux and Windows; package installation and the installed console script pass on all six combinations; C++17 build/CTest passes.
- [x] CodeQL analysis for Python and C++ completes successfully.
- [x] README, architecture, security policy, changelog, environment example, ignore rules, plan, and progress documentation are maintained.
- [x] No secrets or real-person records were introduced; no paid service or runtime dependency was added.
- [ ] Fresh local clone and install verification remains blocked by this execution environment's inability to resolve github.com; hosted GitHub Actions performs repository checkout successfully.
- [ ] Release/backup tags could not be created with the available GitHub operations. The backup branch exists at the original commit.

## Prioritized milestones

1. **P0 — Scope and safety boundaries:** complete for a synthetic-data prototype.
2. **P1 — Core local workflow:** complete.
3. **P2 — Verification:** local unit/integration, package build/install, and C++ tests pass; remote cross-platform matrix and CodeQL pass.
4. **P3 — Delivery:** source, docs, package-install CI, and CodeQL are committed to main.
5. **P4 — Operational production gate:** not complete and must not be bypassed. Requires jurisdiction-specific legal/privacy review, authenticated role-based access, encryption at rest and in transit, managed keys, audited access, tested retention/deletion, incident response, independent security review, operational ownership, and validated human-review procedures. It also requires a reviewed threat model, backup policy, and recovery plan.

## Known environment limitations

- The local container could not resolve github.com, so a fresh local git clone was unavailable. All remote file and commit operations were verified through the authenticated GitHub connection; GitHub Actions successfully checked out the repository on its hosted runners.
- The available GitHub connector exposes branch operations but no tag/release creation action. The `backup-before-agent` branch exists, but a `backup-before-agent` tag and release tag are not present.
- Branch-protection metadata returned 403 from the integration. Fast-forward updates to main succeeded; branch-protection settings were not changed.
- No hosted deployment is configured. This remains a local CLI prototype and is not approved for real-person records.
