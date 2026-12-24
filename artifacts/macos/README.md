# macOS audit evidence index

Full findings, expected/actual results, and limitations: [`reports/macos-audit-report.md`](reports/macos-audit-report.md).

- Host: macOS 26.6.2 (`25G83`), arm64 Apple M2 (`Mac14,2`), active GUI.
- Build under test: fresh current-source packaged app/DMG (`UMBA DIVE` 0.3.0, ad-hoc audit copy `ai.umba.dive.audit`, bundled Python 3.13.18). The older `/Applications/UMBA DIVE.app` was not used as evidence.
- Privacy: all media is cropped or window-scoped to UMBA DIVE; no keys, request secrets, or user browser content are stored. The Keychain prompt screenshot shows only the system prompt text for the ad-hoc audit copy.

## Reports and logs

| Path | Contents |
|---|---|
| `reports/macos-audit-report.md` | Final feature-by-feature audit, defect analysis/fix, screen-recording verification, NOT VERIFIED list |
| `reports/functionality-inventory.md` | Pre-test scope checklist prepared from source/tests/docs |
| `reports/diagnostic-report-clean.txt` | Real Settings > About "Copy a report" output (keys/request text/screen content scrubbed) |
| `reports/diagnostic-report.txt` | Earlier copied report generated during the ad-hoc Keychain prompt check |
| `reports/logs/build-dmg.log` | Current-source DMG build, signature/leak checks, bundled brain self-test |
| `reports/dmg-check/run.AXd8Fi/` | Mounted-DMG self-test result JSON, screenshots, brain log (`ok: true`) |
| `reports/self-test/` | Fresh source-venv self-test result JSON and screenshots |
| `reports/logs/audit-app-launch.log` | Pre-fix/early audit app log, including 02:34 overnight capture failure |
| `reports/logs/audit-app-relaunch.log` | Main packaged audit app log: connections, frame hold/resume, brain-kill recovery, mode switches |
| `reports/logs/brain-logs/` | Brain logs copied from `~/Library/Logs/UMBA DIVE` during audit (bundled Python path, provider, listening) |
| `reports/logs/resource-sampling.log` | Idle `ps`/`lsof` sampling of app and bundled brain |
| `reports/logs/speech-install-parakeet.log`, `speech-install-canary.log` | Real post-fix CLI downloads reaching `ready` |
| `reports/logs/speech-inference.log` | Real on-device inference on fixture WAVs (Parakeet, Canary, Whisper Small) |
| `reports/logs/pytest.log` | Final full Python test run |
| `reports/logs/pytest-quiet-run1.log` | Earlier full Python run, exit 0 (quiet summary suppressed by config) |
| `reports/logs/pytest-enospc-invalid.log` | Earlier invalid run polluted by disk-full (ENOSPC); not test evidence |
| `reports/logs/swift-test.log` | Swift test run (714 tests / 75 suites passed) |
| `reports/logs/cli-doctor.log` | `umbadive doctor` CLI smoke output |
| `reports/logs/cleanup-restore.log` | Verification that audit processes/data were restored/cleaned up |
| `reports/state/` | Final readiness snapshot, audit history, and memory copies captured before restoring user data |

## Recordings

| File | Size / duration | Contents |
|---|---|---|
| `recordings/02-commandbox-demo-dryrun.mp4` | 540x940, 19.67 s, H.264 MP4 | Command box demo dry-run, answer card, Copy/Insert/Dismiss interaction |
| `recordings/03-settings-voice-whisper-small-download.mp4` | 700x552, 62.13 s, H.264 MP4 | Settings > Voice Whisper Small download progress to ready/In use |
| `recordings/04-settings-privacy-permissions.mp4` | 1624x1328 (2x), 2.98 s, H.264 MP4 | Settings > Privacy showing Screen Recording/Accessibility/Microphone checkmarks |

## Screenshots (window-scoped or cropped)

| Screenshots | Contents |
|---|---|
| `01`–`06` | First-run onboarding (pre-fix source build): model picker, Demo, permissions, dry-run ready, practice, practice window |
| `07`, `08` | Onboarding voice step; pre-fix Parakeet failure showing `Download failed (HTTPStatusError)...` |
| `09`–`15` | Fresh packaged audit onboarding: agent step, share disclosure, voice model list, Parakeet progress, Parakeet ready/selected, practice, practice done |
| `16`–`18` | Command box fresh Demo, Demo answer card, History window |
| `19`–`30` | Settings panes: General, Voice (Parakeet installed), Voice list, Whisper download progress/ready, Models, Safety, Shortcuts, Privacy, About, report copied, ad-hoc Keychain prompt |
| `31`–`33` | Reconnect problem card, Live refused with local STT, fresh Demo answer |
| `34`–`39` | General toggles/persistence, Voice Whisper in use, spoken-replies toggle on |
| `40`–`49` | Privacy top, permissions, app note added/remove confirmation, memory cleared/off, Private mode selection |
| `50`–`51` | Safety pane, Shortcuts pane (including talk-shortcut conflict note) |
| `52`–`54` | Update check no-key alert, clean About report copy, command box after brain-kill recovery |
| `55`–`56` | Guide mode answer, Background/Demo dry-run answer |
