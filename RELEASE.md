# Release and signing runbook

This document is for building and verifying the macOS deliverable in this
checkout. It describes the scripts, what they prove, and exactly how a future
Developer ID signed and notarized release would be produced.

## What this delivery is

- Product: **UMBA DIVE 0.3.0**
- Company: **UMBA Consulting Engineers** (https://umbaconsulting.com)
- Bundle identifier: `ai.umba.dive`
- App executable: `UMBADIVE`
- Canonical disk image: `UMBA-DIVE.dmg`
- Canonical app bundle: `UMBA DIVE.app`
- Upstream: https://github.com/walidboulanouar/freefall (MIT; see `LICENSE`
  and `NOTICE`)

The local build is **ad-hoc signed** because this machine has no Developer ID
certificate and no notary credentials. The v0.3.0 DMG is published as a GitHub
Release pre-release with `SHA256SUMS` and an SPDX SBOM:

- [v0.3.0 release](https://github.com/ivonexauce/UMBA-DIVE/releases/tag/v0.3.0)
- [UMBA-DIVE.dmg](https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/UMBA-DIVE.dmg)
  (122,838,002 bytes; SHA-256
  `9d7f9be1eddc1036ce5d1c57ecdc28b671dc93817365822277afc6f71caa04aa`)
- [SHA256SUMS](https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/SHA256SUMS)

Because it is ad-hoc signed and not notarized, macOS Gatekeeper blocks the
first open of a downloaded copy until the user approves it once in System
Settings > Privacy & Security ("Open Anyway"). Windows and Linux installers
remain pending publication. No force-push, tag rewrite, or remote ref deletion
is part of the build.

## Reproducible scripts

Run from the repository root, in this order:

```sh
scripts/release/env.sh       # toolchain, .venv, pinned dev dependencies
scripts/release/build.sh     # Swift app in app/build/UMBA DIVE.app
scripts/release/test.sh      # Python, Swift, Rust fmt and tests
scripts/release/package.sh   # DMG + dist/UMBA DIVE.app
scripts/release/verify.sh    # mount/self-test, checksums, reports
```

`scripts/release/run-all.sh` runs all five. Logs are written under
`build/release-logs/` and are not part of the release artifact.

`scripts/release/verify.sh` writes:

- `dist/checksums.txt` (SHA-256 for the DMG, the app binary, Info.plist, the
  two reports, and the copied install, limitations and release documents)
- `dist/test-report.md`
- `dist/release-report.md`

`scripts/build_dmg.sh` also writes `dist/SHA256SUMS` in the format the
upstream release workflow expects. The additional local files in `dist` are
delivery evidence for this checkout; the GitHub release workflow uploads only
the installer assets it is designed to publish.

## Build prerequisites

- macOS 14 or later, Apple silicon (arm64).
- Command Line Tools with Swift 6 (`xcode-select --install`).
- Python 3.11 or newer, or `uv` (the scripts create `.venv`).
- Rust toolchain for the Rust tests and the optional client builds. The
  repository pins a toolchain in the Makefile/CI; this local run records the
  versions actually used in `dist/release-report.md`.
- Network access for the pinned Python runtime and wheels during the DMG
  build, and for the pinned dev dependencies.

## Current signing and notarization status

The build machine has:

- no `Developer ID Application` certificate in the login Keychain;
- no `FREEFALL_NOTARY_PROFILE` and no App Store Connect API key;
- therefore no way to produce a signed, notarized, Gatekeeper-accepted build.

The scripts do not pretend otherwise. They build with
`FREEFALL_SIGNING=adhoc`, report `Signature=adhoc`, skip notarization, and
state the limitation in the release report. Do not describe this artifact as
signed, notarized, or production-ready.

## Future: Developer ID signed and notarized release

1. Install a **Developer ID Application** certificate in the login Keychain.
2. Either create a notarytool keychain profile:

   ```sh
   xcrun notarytool store-credentials "umbadive-notary" \
     --apple-id "APPLE_ID" --team-id "TEAM_ID" --password "APP_SPECIFIC_PASSWORD"
   ```

   or obtain an App Store Connect API key (`.p8`) and its key ID and issuer ID.

3. Export the names only; never commit the values or the `.p8` file:

   ```sh
   export FREEFALL_SIGN_ID="Developer ID Application: Your Name (TEAMID)"
   export FREEFALL_NOTARY_PROFILE="umbadive-notary"
   # or:
   # export FREEFALL_NOTARY_KEY="/secure/path/AuthKey_XXXXXXXXXX.p8"
   # export FREEFALL_NOTARY_KEY_ID="XXXXXXXXXX"
   # export FREEFALL_NOTARY_ISSUER="00000000-0000-0000-0000-000000000000"
   ```

4. Build, notarize, staple, and verify:

   ```sh
   scripts/build_dmg.sh --check
   ```

   With `FREEFALL_SIGN_ID` and a complete notary setup, the script signs with a
   secure timestamp, submits the app and DMG with `notarytool`, staples both,
   and runs `scripts/check_dmg.sh`. Without the certificate it stops at the
   documented ad-hoc mode; without a complete notary setup it refuses to ship a
   half-signed release.

5. Verify the result independently:

   ```sh
   codesign --verify --strict --deep "dist/UMBA DIVE.app"
   codesign -dv --verbose=4 "dist/UMBA DIVE.app"
   spctl --assess --type execute --verbose "dist/UMBA DIVE.app"
   xcrun stapler validate "dist/UMBA-DIVE.dmg"
   shasum -a 256 -c dist/checksums.txt
   ```

6. Upload only the installer assets the release workflow expects. The local
   `dist/release-report.md`, `dist/test-report.md`, `dist/checksums.txt`, and
   `dist/UMBA DIVE.app` are delivery evidence; they are not a substitute for a
   notarized DMG.

## Never do

- Do not commit certificates, private keys, API keys, notary credentials, or
  Keychain exports.
- Do not claim a build is notarized or Gatekeeper-accepted when it is not.
- Do not force-push or delete remote refs as part of a release.
- Do not rewrite upstream Freefall history or remove its copyright notice.
