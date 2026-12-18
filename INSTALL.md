# Install UMBA DIVE

UMBA DIVE is a rebranded, independently maintained edition of the open-source
Freefall project by UMBA Consulting Engineers. See [README.md](README.md) and
[NOTICE](NOTICE) for the full product documentation and provenance.

This checkout ships a local macOS build:

- `dist/UMBA-DIVE.dmg`
- `dist/UMBA DIVE.app`
- `dist/checksums.txt`
- `dist/release-report.md`
- `dist/test-report.md`

The build is **ad-hoc signed, not Developer ID signed and not notarized**. It
runs on the Mac that built it; on another Mac macOS Gatekeeper will block the
first launch until you explicitly allow it. See [LIMITATIONS.md](LIMITATIONS.md)
and [RELEASE.md](RELEASE.md).

## Requirements

- macOS 14 or later on Apple silicon (arm64).
- For the DMG: no Python, Xcode, or checkout is needed on the target Mac.
- For a source build: the Command Line Tools (`xcode-select --install`) and
  Python 3.11 or newer, or `uv`.

Intel Macs are not supported. Windows and Linux builds are not part of this
local delivery; their upstream preview packaging is documented in the README.

## Install from the DMG

1. Verify the download from the folder that contains `checksums.txt`:

   ```sh
   cd dist
   shasum -a 256 -c checksums.txt
   ```

   Every line must say `OK`. The DMG is the only installer; the app inside it
   contains its own Python runtime and brain.

2. Open `UMBA-DIVE.dmg` and drag **UMBA DIVE** to **Applications**.

3. Open **UMBA DIVE** once. Because this build is not notarized, macOS says it
   cannot check the app. Allow it in one of these ways:

   - Right-click the app in Finder and choose **Open**, then **Open** again; or
   - Open **System Settings > Privacy & Security** and click **Open Anyway**
     next to UMBA DIVE.

   This is needed once per downloaded copy. Do not disable Gatekeeper globally.

4. Follow the first-run onboarding:

   - Try **See it work first** (a dry run that needs no key and captures
     nothing).
   - Pick a model and paste its API key, or pick **Demo** (no key) or **Local**
     (Ollama on this Mac).
   - Read and accept the disclosure of what leaves the Mac and to whom.
   - Grant **Screen & System Audio Recording**, **Accessibility**, and
     **Microphone** to **UMBA DIVE** in System Settings. After Screen Recording,
     choose **Quit & Reopen**. The app cannot grant these permissions itself.

5. Hold the talk shortcut (`⌃Space` by default) and speak, or use the menu-bar
   icon to type a request. Press Escape twice to stop everything.

The app writes readiness information to
`~/Library/Application Support/UMBA DIVE/readiness.json`; it never writes API
keys there.

## Build and run from source

```sh
git clone https://github.com/ivonexauce/UMBA-DIVE
cd UMBA-DIVE
make app
open "app/build/UMBA DIVE.app"
```

`make app` creates `.venv`, installs the pinned Python brain, builds the Swift
app, and signs it with a stable local identity so macOS keeps the permissions
you grant across rebuilds. For an ad-hoc build instead, run
`make app-adhoc`.

For a reproducible release-style build of the checked-in source, use the
scripts in [scripts/release/README.md](scripts/release/README.md):

```sh
scripts/release/env.sh
scripts/release/build.sh
scripts/release/test.sh
scripts/release/package.sh
scripts/release/verify.sh
```

The Python CLI is available at `.venv/bin/umbadive` after `make app` or
`scripts/install.sh --brain`. For example:

```sh
.venv/bin/umbadive doctor
.venv/bin/umbadive run --provider fake:demo --decider local --text "show me a dry run"
```

Nothing is installed system-wide by the source workflow.

## Signing and notarization

This delivery has no Developer ID certificate or notary credentials. The
scripts therefore produce an ad-hoc build and say so. The exact commands for a
future signed, notarized release are in [RELEASE.md](RELEASE.md). A Developer ID
build needs an Apple Developer account; it is not required for local use.

## Uninstall

Quit UMBA DIVE, then remove the app and, only if you want to remove its local
state:

```sh
rm -rf "/Applications/UMBA DIVE.app"
rm -rf "$HOME/Library/Application Support/UMBA DIVE"
rm -rf "$HOME/Library/Logs/UMBA DIVE"
rm -rf "$HOME/.umbadive" "$HOME/.config/umbadive"
```

The API keys saved in the app live in the login Keychain under the service
`ai.umba.dive`; remove them with Keychain Access if desired. Removing the app
does not remove them automatically.
