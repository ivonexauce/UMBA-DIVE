# Local release scripts

These scripts are the repeatable path from this checkout to the verified local
delivery in `dist/`. They are macOS/Apple-silicon only and never upload,
notarize without credentials, force-push, or delete refs.

| Script | What it does | Output |
| --- | --- | --- |
| `env.sh` | Checks macOS/Swift/Python/Rust, creates `.venv`, installs the dev extra | version report |
| `build.sh` | Builds the Swift app with an ad-hoc signature | `app/build/UMBA DIVE.app` |
| `test.sh` | Python pytest, Swift tests (`--no-parallel`), Rust fmt and tests | `build/release-logs/*.log` |
| `package.sh` | Builds the DMG with the bundled brain, copies the app to dist | `dist/UMBA-DIVE.dmg`, `dist/UMBA DIVE.app` |
| `verify.sh` | Mounts the DMG, runs the app self-test, checks signatures/plist, writes and verifies reports/checksums | `dist/checksums.txt`, `dist/release-report.md`, `dist/test-report.md`, copied docs |
| `run-all.sh` | Runs the five scripts in order | the full delivery |

## Common options

- `ONLY=python scripts/release/test.sh` (or `swift`, `rust`, or a quoted list)
  runs a subset of the checks.
- `RELEASE_LOG_DIR=/path scripts/release/test.sh` moves the logs.
- `FREEFALL_SIGN_ID` and a complete `FREEFALL_NOTARY_PROFILE` or API-key setup
  make `package.sh` produce a Developer ID signed, notarized build. Without
  them it produces the honest ad-hoc build documented in
  `../../RELEASE.md` (the runbook at the repository root, which `verify.sh`
  copies into `dist/`).

## What `verify.sh` proves

- The DMG mounts read-only and contains `UMBA DIVE.app`.
- The app's own `--self-test` runs with a clean `PATH`, starts the bundled
  brain, selects the Demo model, and finishes a dry run without a key or a
  permission grant.
- The copied app verifies with `codesign --verify --strict --deep`.
- The bundle id is `ai.umba.dive` and the version is `0.3.0`.
- Every checksum in `dist/checksums.txt` matches.
