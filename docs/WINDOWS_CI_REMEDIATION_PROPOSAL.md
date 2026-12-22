# Windows CI Remediation — PR #7

**Repository:** `ivonexauce/UMBA-DIVE`
**PR:** #7 (head branch `production/remediation-pr7`, base `rebrand/umba-dive`)
**Starting head SHA:** `414ed7ccd9034c6d36e5f0cbf6914141522a59f7`
**Failing CI run:** `50846572075` (job `rust-windows`, job id `156958024534`)
**Status:** Source fix implemented and awaiting CI validation. PR #7 is not merged.
**Document date:** 2026-12-22

> This file was the proposal-only document before approval. With the user's
> direction to resolve and merge everything, the approved implementation
> is recorded here. The earlier "headless runner / skip the test" proposal
> was based on an incorrect reading of the CI log and is withdrawn — see
> §2 and `docs/WINDOWS_CI_FAILURE_INVESTIGATION.md`.

---

## 1. Initial repository state

| Item | Value |
|------|-------|
| Branch | `production/remediation-pr7` |
| HEAD | `414ed7ccd9034c6d36e5f0cbf6914141522a59f7` |
| PR #7 | 7 commits, 53 files, base `rebrand/umba-dive` @ `1e48f2bcc806c3052f3b7d4bc3bcbcb4ca935358` |
| Previous CI run | `50846572075` — 15 jobs success, `rust-windows` failed, `install` cancelled (concurrency) |
| Previous CodeQL run | `50846571912` — 4/4 jobs success; alerts 236/237/238/239 `fixed` |
| PR touches Rust/Windows files | **No** |
| Unrelated working-tree changes | `tests/test_update.py` (pre-existing user edit, preserved untouched) |
| Untracked user files | `node_modules/`, `package.json`, `package-lock.json`, `qa/`, `screenshots/`, `test-results/` (preserved) |

## 2. Verified root cause

### 2.1 What the log proves

From the raw job log of `rust-windows` / job `156958024534`:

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
  process didn't exit successfully: ... (exit code: 0xc0000005, STATUS_ACCESS_VIOLATION)
```

`capture e2e: frame 1024x768` is printed only after `b.capture.grab(1, &plan)`
returns `Ok`. So on the `windows-latest` runner:

- `WinCapture::new` succeeded (D3D11 device creation, `GraphicsCaptureSession::IsSupported() == Ok(true)`, monitor enumeration);
- `grab` **succeeded and produced a 1024x768 frame** and a JPEG;
- the three assertions after it are pure Rust and produced no panic message;
- the harness never printed `ok` — the process died after the frame, before the test returned.

The remaining work after the last printed line is destruction of the
capture objects.

### 2.2 The defect: drop order of `WinCapture`

`clients/windows/src/win/capture.rs`:

```rust
pub struct WinCapture {
    d3d: D3d,                          // D3D11 device/context and IDirect3DDevice
    jpeg: Jpeg,
    monitors: Vec<Monitor>,
    streams: HashMap<isize, Stream>,   // open frame pool + capture session per monitor/window
    target: Option<TargetBinding>,
}
```

There was no `Drop` impl for `WinCapture`. Rust drops struct fields in
declaration order, so `d3d` was released **before** `streams`. Each `Stream`
then ran:

```rust
impl Drop for Stream {
    fn drop(&mut self) {
        let _ = self.session.Close();
        let _ = self.pool.Close();
    }
}
```

Closing the frame pool and capture session after the device that feeds
them was released — while Windows' capture runtime may still be delivering
frames — faults natively with `STATUS_ACCESS_VIOLATION` (0xc0000005).

This is a **product lifetime bug in the Windows client**, exposed by the
runner's timing. The same `WinCapture` is created by `run_real()` and held
for a real session, so the same teardown order applies when a user exits
the real app after a capture session.

### 2.3 Why the earlier "headless runner" conclusion was wrong

The first investigation assumed `grab` crashed in `CreateForMonitor` /
`StartCapture` because the runner is a headless VM. The log shows the
opposite: capture completed and returned a frame. No environment guard is
warranted — and a guard would have skipped a working mandatory test while
leaving the real teardown bug in the product.

`capture_unavailable()` in `clients/windows/src/frame.rs` (session 0 and
`IsSupported()` checks) is unrelated and remains correct; the session on the
runner is interactive enough for capture, and `IsSupported()` returned true
accurately.

### 2.4 Not a PR #7 regression

`git diff rebrand/umba-dive HEAD` shows no changes under `clients/` or
`.github/`. The same test, `capture.rs`, and `mod.rs` exist on the base
branch. PR #7 did not introduce the defect; it exposed a latent one.

## 3. Chosen architecture (and why the alternatives were rejected)

The user's proposed A + D hybrid was evaluated against the evidence:

| Approach | Evaluation | Decision |
|----------|------------|----------|
| **A. Capability pre-check / skip** | Capture is available on the runner (frame captured). A probe would either return true (no effect) or falsely skip a working test and conceal the real teardown bug. A probe that calls capture APIs risks the same native crash. | **Rejected** |
| **B. Mockable capture boundary** | The real capture already runs successfully in CI; mocking would reduce genuine coverage and change production abstractions without cause. | **Rejected** |
| **C. Dedicated interactive Windows runner** | Not needed: the hosted runner captures fine. Adds paid/self-hosted infrastructure and approval burden. | **Rejected** |
| **D. Separate mandatory and capture E2E jobs** | The workflow already runs each E2E test in its own process. Splitting would change required-check names / branch protection without fixing the bug. Reconsider only if a genuinely environment-dependent Windows test appears. | **Deferred** |
| **Direct lifetime fix (selected)** | Fix the drop order in `WinCapture`; keep the real capture test unguarded and mandatory. | **Implemented** |

No test is skipped, ignored, mocked, or weakened. No `continue-on-error`.
No workflow change.

## 4. Changes implemented

### 4.1 `clients/windows/src/win/capture.rs` (+13 lines)

```rust
impl Drop for WinCapture {
    /// Stop every capture session before the device that feeds it goes away.
    /// Fields drop in declaration order, so without this `d3d` would be
    /// released first and each `Stream` would close its session and frame
    /// pool afterwards, against a device that no longer exists: a native
    /// access violation (0xc0000005) after a successful frame, as the
    /// windows-latest e2e test showed. Clearing the map here runs each
    /// `Stream::drop` while `d3d` is still alive.
    fn drop(&mut self) {
        self.streams.clear();
    }
}
```

`Drop::drop` runs before fields are dropped, so every capture session and
frame pool is closed while the D3D11 device is alive. The fields then drop
normally (`d3d` first, with an empty `streams` map). The real client gets
the same protection.

### 4.2 `clients/windows/tests/e2e_windows.rs` (+4 lines)

The test now releases the backends explicitly and logs it:

```rust
    // Release the session while the process is still here: a teardown fault
    // must name its step instead of surfacing as a bare exit code.
    drop(b);
    eprintln!("capture e2e: released");
```

This is diagnostics only — no assertion was changed or removed. It makes the
next CI log state whether teardown completed.

## 5. Tests executed (local, macOS)

| Check | Toolchain / command | Result |
|-------|---------------------|--------|
| Rust formatting | `cargo fmt --manifest-path clients/Cargo.toml --all --check` (1.99.0) | pass |
| Windows target type-check | `make check-windows` — `cargo check --workspace --all-targets --target x86_64-pc-windows-msvc`, `RUSTFLAGS=-D warnings`, pinned 1.98.1 | pass |
| Clippy, native | `cargo clippy --workspace --all-targets -- -D warnings`, pinned 1.98.1 | pass |
| Clippy, Windows target | `cargo clippy --workspace --all-targets --target x86_64-pc-windows-msvc -- -D warnings`, pinned 1.98.1 | pass |
| Rust tests, native | `cargo test --locked --manifest-path clients/Cargo.toml`, pinned 1.98.1 | see §9 |
| Python suite | `.venv/bin/python -m pytest -q` | see §9 |
| Ruff lint/format | `make ci-lint` | see §9 |

The Windows-only E2E binary (`#![cfg(windows)]`) does not compile or run on
macOS by design; it is validated by Windows CI. The cross-target `check` and
`clippy` compile its source for `x86_64-pc-windows-msvc`.

## 6. Tests skipped or weakened

**None.** No test was removed, ignored, marked `#[ignore]`, mocked, or
weakened. No condition was added that skips the capture test. No workflow
`continue-on-error`. The cap on capture verification is the platform gate
that existed before (`#![cfg(windows)]` and `FREEFALL_WINDOWS_E2E=1`).

## 7. Windows CI results

_Pending the CI run for the remediation commit — recorded below once complete._

## 8. Linux CI results

_Pending (unchanged by this Windows-only Rust change) — recorded below once complete._

## 9. Local test results

_Recorded once the detached runs complete._

## 10. CodeQL and security status

The remediation adds 13 lines of Rust to a Windows-only module and 4 lines
to an E2E test. No new dependencies, no workflow changes, no secrets.
CodeQL run `50846571912` (4/4 jobs) passed on the prior head; the run for
the remediation commit is reported in §7.

Alerts 236/237/238/239 on `refs/pull/7/merge`: state `fixed`,
`dismissed_at: null` (fixed by earlier PR commits, not dismissed).

## 11. Remaining limitations and risks

- **Cannot run the Windows binary locally on macOS.** The fix is validated by
  `cargo check`/`clippy` for the Windows target and by GitHub Actions; the
  definitive confirmation is the `rust-windows` E2E step in CI.
- **Hypothesis confirmation.** The drop-order explanation matches the log
  (crash after a successful frame, no assertion failure). The new
  `capture e2e: released` marker will confirm teardown. If the runner still
  faults:
  - a crash before `released` would mean another object in the `WinCapture`
    teardown order (`jpeg`, frame pool internals) needs attention;
  - the next diagnostic step is to close the session and pool explicitly
    before dropping frames/pools in `Stream::drop`, without skipping the test.
- **Behavioral scope.** The change only affects teardown of capture objects
  on Windows. Capture, privacy, permissions, UI, protocol, Linux and macOS
  paths are untouched.
- **Latent bug on base.** Because the defect exists on `rebrand/umba-dive`
  too, merging PR #7 carries the fix to that branch; leaving the base
  unchanged would keep the teardown fault on `main` after integration.

## 12. Rollback

Revert the single remediation commit. There are no schema, protocol, or
workflow changes and no data migration; reverting restores the previous code
exactly. (`WinCapture::drop` is additive; no call sites change.)

## 13. Files changed by this remediation

| File | Change |
|------|--------|
| `clients/windows/src/win/capture.rs` | `impl Drop for WinCapture` closes streams before `d3d` is released |
| `clients/windows/tests/e2e_windows.rs` | explicit `drop(b)` + `capture e2e: released` diagnostic line |
| `docs/WINDOWS_CI_FAILURE_INVESTIGATION.md` | corrected investigation with log evidence |
| `docs/WINDOWS_CI_REMEDIATION_PROPOSAL.md` | this document |

Not changed: `.github/workflows/ci.yml`, `clients/windows/src/frame.rs`,
`clients/windows/src/win/mod.rs`, any macOS/Linux/shared source, tests other
than the diagnostic lines above, dependencies, Cargo manifests, workflows.

## 14. Final recommendation

1. Push the remediation on `production/remediation-pr7` and wait for the full
   GitHub Actions CI + CodeQL runs for the new head.
2. If `rust-windows` passes (with the capture test genuinely run, not skipped)
   and all other jobs are green, merge PR #7 into `rebrand/umba-dive`.
3. Then integrate `rebrand/umba-dive` into `main` as directed.
4. Hostinger deployment remains owner-only; no deployment, DNS, SSL, or
   `public_html` change was made in this work.
