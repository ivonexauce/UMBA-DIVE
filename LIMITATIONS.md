# Known limitations

This file describes the limits of the local **UMBA DIVE 0.3.0** delivery in
this checkout. It is not a substitute for the upstream documentation.

## Signing and distribution

- **Unsigned by Apple / ad-hoc signed.** There is no Developer ID Application
  certificate and no notary credentials on the build machine. The app and DMG
  are ad-hoc signed, not notarized, and Gatekeeper will block a downloaded copy
  on another Mac until the user allows it. This is reported honestly in
  `dist/release-report.md`.
- **No production update feed.** The update check and update-install code paths
  are preserved, but this delivery does not publish a signed update manifest or
  a release feed. Do not treat `Check for Updates` as a production update
  channel.
- **No GitHub release was created** by this local build. The GitHub repository
  configuration and contributor history are separate from the DMG artifact.

## Platforms

- **macOS only.** The delivered DMG is for macOS 14 or later on Apple silicon
  (arm64). Intel Macs are not supported.
- **Windows and Linux are previews.** Their source trees and packaging remain in
  the repository, but this delivery did not build or verify a Windows MSI or a
  Linux AppImage. Do not assume those installers are part of this artifact.
- **No iOS, iPadOS, Android, or web client.**

## Permissions and automation

- Screen Recording, Accessibility, Input Monitoring, and Microphone permissions
  must be granted by the user to **UMBA DIVE** itself. Permissions granted to
  Terminal, an IDE, or another host do not apply to the app.
- macOS may require **Quit & Reopen** after Screen Recording is granted.
- The app cannot bypass macOS security prompts, TCC, or an administrator's
  policy. Safety confirmations, dry-run mode, the emergency stop, and the
  acting lock are intentionally preserved and must not be weakened.
- Automation is limited to what the model and the safety gate allow; some apps
  use secure fields, unusual accessibility trees, or protected surfaces that
  cannot be automated.

## Models and network

- No model, API key, or credential is bundled. A real provider needs the user's
  key and network access; **Demo** and **Local** are the no-key options.
- A local model needs a compatible server (for example Ollama) running on the
  machine or a reachable local address. The app does not install model weights.
- On-device speech downloads model files from Hugging Face on first use; it is
  not available offline until those files exist. Live mode streams audio to the
  selected model and is intentionally refused while local speech is on.
- Network access, provider quotas, pricing, and model availability are outside
  this project's control.

## Verification scope

- The test suites in this delivery were run on the build Mac described in
  `dist/test-report.md`. They exercise the Python brain, the Swift packages,
  and the Rust crates; they do not prove behavior on every Mac, every provider,
  or every third-party app.
- `scripts/check_dmg.sh` runs the app's own self-test against the mounted DMG
  with a clean PATH and the Demo model. It does not grant permissions, type into
  other apps, or exercise a real model.
- The local `dist/UMBA DIVE.app` copy and the app inside the DMG are built from
  the same staged bundle. Verify both with `scripts/release/verify.sh`.

## Branding and compatibility

- UMBA DIVE is a rebranded edition of Freefall. The original MIT copyright and
  permission notice are preserved in `LICENSE`; provenance is in `NOTICE`.
- Legacy technical identifiers are intentionally kept for compatibility:
  `FREEFALL_*` environment variables, `freefall/0.2` protocol string,
  `freefall_*` MCP tool names, the owner-role strings, the Rust crate names,
  and the internal Swift target names. They are not user-facing branding.
- The UMBA name, logo, and visual identity belong to UMBA Consulting Engineers;
  the upstream Freefall code remains under its original MIT terms.
