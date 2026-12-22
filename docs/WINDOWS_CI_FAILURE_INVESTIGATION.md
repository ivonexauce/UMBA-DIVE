# Windows CI Failure Investigation — PR #7

**Repository:** `ivonexauce/UMBA-DIVE`
**Branch:** `production/remediation-pr7`
**Head SHA:** `414ed7ccd9034c6d36e5f0cbf6914141522a59f7`
**CI Run ID:** `50846572075` (failed)
**Failing job:** `rust-windows` (job `156958024534`)
**Failing test:** `full_screen_capture_sends_the_primary_display`
**Error:** `0xc0000005 STATUS_ACCESS_VIOLATION`

> **Correction to the first investigation.** An earlier version of this
> document concluded that the GitHub Actions `windows-latest` runner is
> headless and cannot run `Windows.Graphics.Capture`, and recommended
> skipping the test. The job log disproves that conclusion: the capture
> **succeeded** (a 1024x768 frame was read and printed) and the process
> crashed afterwards, before the test harness printed `ok`. The crash is
> in teardown of `WinCapture`, not in capture setup. This document is
> corrected from the raw log of job `156958024534`.

---

## 1. What the job log actually shows

The `Windows end to end on the runner's desktop` step in `.github/workflows/ci.yml`
runs each E2E test in its own process, in listing order, under `bash -e`:

```
== drive_holds_are_tracked_released_and_kept_on_the_target
test drive_holds_are_tracked_released_and_kept_on_the_target ... ok
test result: ok. 1 passed; 0 failed; 0 ignored; 3 filtered out

== full_screen_capture_sends_the_primary_display
running 1 test
capture e2e: backends
capture e2e: display 1 is [0.0, 0.0, 1024.0, 768.0], grabbing
capture e2e: frame 1024x768
error: test failed, to rerun pass `-p umbadive-windows --test e2e_windows`

Caused by:
  process didn't exit successfully: `...\e2e_windows-....exe --exact full_screen_capture_sends_the_primary_display --test-threads=1 --nocapture` (exit code: 0xc0000005, STATUS_ACCESS_VIOLATION)
test full_screen_capture_sends_the_primary_display ...
```

Facts established by these lines:

| # | Fact | Source in log |
|---|------|---------------|
| 1 | `win::init()` succeeded | `capture e2e: backends` follows it |
| 2 | `win::backends(None, false)` succeeded (D3D11 device, `IsSupported() == true`, monitor enumeration) | `capture e2e: display 1 is [0.0, 0.0, 1024.0, 768.0], grabbing` follows it |
| 3 | **`b.capture.grab(1, &plan)` succeeded and produced a frame** | `capture e2e: frame 1024x768` is printed only after `grab` returns `Ok` |
| 4 | The crash is **after** the frame was produced | Nothing was printed after `capture e2e: frame 1024x768` until the harness error |
| 5 | The test harness never printed `ok` | Harness prints `test NAME ... ` before running and appends `ok` only when the test returns; only the prefix appears |
| 6 | The other two E2E tests did not run in this job | `bash -e` stops the `for` loop at the first failing command; only `drive_holds_...` ran before the crash |

**Capture works on `windows-latest`.** `IsSupported()` is not lying, monitors
exist, `CreateForMonitor` / `StartCapture` / frame readback / JPEG encode all
returned successfully. The failure is after the frame.

## 2. Where the crash is

The test (`clients/windows/tests/e2e_windows.rs`) after the frame line is:

```rust
let f = b.capture.grab(1, &plan).unwrap();
eprintln!("capture e2e: frame {}x{}", f.width, f.height);
assert_eq!(&f.jpeg[..2], &[0xFF, 0xD8]);       // pure Rust, passed
assert_eq!(f.owner, None);                     // pure Rust, passed
assert!(f.width as f64 <= bounds[2] && f.width <= 1920 && f.height > 0); // pure Rust, passed
// end of function: `b` (Backends -> Box<dyn Capture> = WinCapture) is dropped
```

A failed assertion would have printed a Rust panic message. None was printed.
The only remaining work is destruction of the capture objects.

`WinCapture` (`clients/windows/src/win/capture.rs`):

```rust
pub struct WinCapture {
    d3d: D3d,                 // ID3D11Device, ID3D11DeviceContext, IDirect3DDevice
    jpeg: Jpeg,
    monitors: Vec<Monitor>,
    streams: HashMap<isize, Stream>,  // open Direct3D11CaptureFramePool + GraphicsCaptureSession
    target: Option<TargetBinding>,
}
```

`WinCapture` had **no `Drop` impl**. Rust drops struct fields in declaration
order, so `d3d` is released first and `streams` last. Each `Stream` has:

```rust
impl Drop for Stream {
    fn drop(&mut self) {
        let _ = self.session.Close();
        let _ = self.pool.Close();
    }
}
```

So the sequence at the end of the test was:

1. `d3d` released (`IDirect3DDevice`, D3D11 device and context).
2. `streams` dropped → `session.Close()` → `pool.Close()` on frame-pool /
   session objects whose capture pipeline was feeding from that released
   device, while Windows' capture runtime may still be delivering frames.

That ordering is a native access violation (`0xc0000005`) in the Windows
Graphics Capture runtime.

## 3. Confirmations and open points

| Claim | Status |
|-------|--------|
| PR #7 changes no Rust/Windows/capture/E2E file | **Verified**: `git diff rebrand/umba-dive HEAD` shows no changes under `clients/` |
| Same test and same `capture.rs` exist on `rebrand/umba-dive` | **Verified**: 7 commits, 53 files in PR #7; Rust files identical to base |
| Capture succeeds on `windows-latest` | **Verified**: `capture e2e: frame 1024x768` |
| Crash is after capture returns, during teardown | **Verified**: no assertion message; crash after frame print and before harness `ok` |
| Crash is specifically `session.Close()` / `pool.Close()` against a released device | **Strongly supported by the drop order; to be confirmed by the next CI run** (a `capture e2e: released` marker was added after explicit `drop(b)`) |
| Runner is headless / capture unavailable | **Disproved** by the log for the frame path |
| `install` job cancellation | **Verified expected**: `concurrency.cancel-in-progress` on PR runs supersedes the previous run for `ci-7` |
| CodeQL run `50846571912` | **Success** (4/4 jobs); alerts 236/237/238/239 `fixed`, not dismissed |

**Not a PR #7 regression.** The same code is on `rebrand/umba-dive`; the bug is
latent in the Windows client and exposed by the runner's capture timing.
It was not introduced by PR #7.

## 4. Product impact

The same `WinCapture` is used by the real client: `run_real()` in
`clients/windows/src/lib.rs` builds `win::backends(...)` and holds it for the
session. A normal session end drops `WinCapture` in the same order, so a real
user closing the app after a capture session can hit the same teardown fault.
This is a product lifetime bug, not a test-only issue.

## 5. Rejected remediation (capability skip)

A capability guard (`is_capture_available()` returning false on "headless"
runners) was evaluated and **rejected**:

- Capture is available on the runner; a guard would either return true (no
  effect) or falsely skip a working, mandatory test.
- Skipping would hide the real teardown defect and would violate the rule
  that a skipped capture test must never be reported as coverage.
- No `IsSupported()`-based probe can distinguish "will crash on teardown"
  because the crash is in our own object lifetime, not in the environment.

## 6. Implemented remediation

See `docs/WINDOWS_CI_REMEDIATION_PROPOSAL.md`.

- `WinCapture` now implements `Drop` and clears `streams` while `d3d` is still
  alive, so capture sessions are closed before the device is released.
- The E2E test explicitly drops the backends and prints `capture e2e: released`
  so a teardown failure names its own step in CI.

## 7. CI history

| Run | Job | Result |
|-----|-----|--------|
| `50846572075` (head `414ed7c`) | `rust-windows` / job `156958024534` | **failure** — `0xc0000005` after `capture e2e: frame 1024x768` |
| `50846572075` | `install` | cancelled (concurrency, expected) |
| `50846572075` | 15 other jobs | success |
| `50846571912` | CodeQL (4 jobs) | success |
