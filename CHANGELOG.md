# Changelog

## 0.2.0 - 2026-12-22

- Hardened SQLite file creation by restricting permissions before schema initialization and rejecting symbolic-link database paths.
- Enabled SQLite secure-delete behavior and added database schema versioning and integrity diagnostics.
- Added the `doctor` command for integrity and local permission checks.
- Added match signal coverage and explicit reporting of unavailable optional comparison signals.
- Rejected selected bidirectional formatting controls and tightened minimum-score validation for non-finite and oversized values.
- Expanded the test suite to cover symlink rejection, diagnostics, signal coverage, and edge-case validation.
- Expanded CI to test Linux and Windows Python environments and added CodeQL scanning for Python and C++.

## 0.1.0 - 2026-12-22

- Added local-first case and sighting intake, listing, candidate ranking, and deliberate deletion.
- Added bounded input validation and SQLite persistence using parameterized statements.
- Added explainable non-biometric scoring that requires human review.
- Added unit/integration tests, CMake/CTest smoke coverage, and GitHub Actions CI.
- Added architecture, security, plan, progress, configuration, and usage documentation.
- Documented that authentication, encryption, audit controls, retention automation, and operational approval remain production gates.
