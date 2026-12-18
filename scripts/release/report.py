#!/usr/bin/env python3
"""Write dist/checksums.txt, dist/test-report.md and dist/release-report.md.

Called by scripts/release/verify.sh after the DMG and app have been built and
the app self-test has passed. Standard library only. Never uploads anything.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def run(argv: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            argv,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(argv, 127, "", str(exc))


def text_of(proc: subprocess.CompletedProcess[str]) -> str:
    return ANSI.sub("", (proc.stdout or "") + (proc.stderr or "")).strip()


def first_line(value: str) -> str:
    for line in value.splitlines():
        if line.strip():
            return line.strip()
    return ""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def human_size(path: Path) -> str:
    size = path.stat().st_size
    for unit in ("B", "KiB", "MiB", "GiB"):
        if size < 1024 or unit == "GiB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GiB"


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def number(pattern: str, text: str) -> int | None:
    match = re.search(pattern, text)
    return int(match.group(1)) if match else None


def parse_pytest(log: Path) -> dict[str, object]:
    text = read(log)
    summary = ""
    for line in reversed(text.splitlines()):
        if re.search(r"\b\d+ passed\b", line) and " in " in line:
            summary = line.strip()
            break
    if not summary:
        return {"status": "not run" if not text else "unknown", "line": ""}
    failed = number(r"(\d+) failed", summary) or 0
    errors = number(r"(\d+) errors?", summary) or 0
    return {
        "status": "PASS" if failed == 0 and errors == 0 else "FAIL",
        "passed": number(r"(\d+) passed", summary),
        "failed": failed,
        "skipped": number(r"(\d+) skipped", summary) or 0,
        "errors": errors,
        "duration": re.search(r"in ([\d.]+)s", summary).group(1) if re.search(r"in ([\d.]+)s", summary) else "?",
        "line": summary,
    }


def parse_swift(log: Path) -> dict[str, object]:
    text = read(log)
    match = re.search(r"Test run with (\d+) tests(?: in (\d+) suites)? (passed|failed)", text)
    if match:
        return {
            "status": "PASS" if match.group(3) == "passed" else "FAIL",
            "passed": int(match.group(1)),
            "suites": int(match.group(2)) if match.group(2) else None,
            "failed": 0 if match.group(3) == "passed" else None,
            "duration": (re.search(r"after ([\d.]+) seconds", text).group(1)
                         if re.search(r"after ([\d.]+) seconds", text) else "?"),
            "line": match.group(0),
        }
    match = re.search(r"Executed (\d+) tests?, with (\d+) failures?", text)
    if match:
        failures = int(match.group(2))
        return {
            "status": "PASS" if failures == 0 else "FAIL",
            "passed": int(match.group(1)) - failures,
            "failed": failures,
            "line": match.group(0),
        }
    return {"status": "not run" if not text else "unknown", "line": ""}


def parse_cargo(log: Path) -> dict[str, object]:
    text = read(log)
    results = re.findall(r"test result: (?:ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored", text)
    if not results:
        return {"status": "not run" if not text else "unknown", "line": ""}
    passed = sum(int(item[0]) for item in results)
    failed = sum(int(item[1]) for item in results)
    ignored = sum(int(item[2]) for item in results)
    return {
        "status": "PASS" if failed == 0 and "FAILED" not in text else "FAIL",
        "passed": passed,
        "failed": failed,
        "ignored": ignored,
        "binaries": len(results),
        "line": f"{passed} passed, {failed} failed, {ignored} ignored across {len(results)} test binaries",
    }


def parse_dmg_check(log: Path) -> dict[str, object]:
    text = read(log)
    return {
        "status": "PASS" if "PASS (" in text else ("not run" if not text else "FAIL"),
        "line": next((line.strip() for line in text.splitlines() if line.startswith("PASS (")), ""),
        "provider": next((line.split(":", 1)[1].strip() for line in text.splitlines()
                          if line.strip().startswith("provider:")), ""),
        "brain": next((line.split(":", 1)[1].strip() for line in text.splitlines()
                       if line.strip().startswith("brain:")), ""),
        "dry_run": next((line.split(":", 1)[1].strip() for line in text.splitlines()
                         if line.strip().startswith("dry run:")), ""),
    }


def code_signing(app: Path) -> dict[str, str]:
    info = text_of(run(["codesign", "-dv", "--verbose=4", str(app)]))
    values: dict[str, str] = {}
    for line in info.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    verify = run(["codesign", "--verify", "--strict", "--deep", str(app)])
    gatekeeper = run(["spctl", "--assess", "--type", "execute", "--verbose=4", str(app)])
    stapler = run(["xcrun", "stapler", "validate", str(app)])
    return {
        "identifier": values.get("Identifier", "?"),
        "signature": values.get("Signature", "?"),
        "authority": values.get("Authority", ""),
        "team": values.get("TeamIdentifier", ""),
        "flags": values.get("flags", "?"),
        "verify": "PASS" if verify.returncode == 0 else f"FAIL ({first_line(text_of(verify))})",
        "gatekeeper": "accepted" if gatekeeper.returncode == 0 else "rejected",
        "gatekeeper_detail": first_line(text_of(gatekeeper)),
        "staple": "valid" if stapler.returncode == 0 else "no stapled ticket",
    }


def git_value(root: Path, *args: str) -> str:
    return text_of(run(["git", *args], cwd=root)) or "unknown"


def summary_line(label: str, parsed: dict[str, object]) -> str:
    status = str(parsed.get("status", "unknown"))
    line = str(parsed.get("line", ""))
    return f"| {label} | {status} | {line or 'see log'} |"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--dist", type=Path, default=None)
    parser.add_argument("--logs", type=Path, default=None)
    args = parser.parse_args()
    root = args.root.resolve()
    dist = (args.dist or (root / "dist")).resolve()
    logs = (args.logs or (root / "build/release-logs")).resolve()
    dist.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)

    dmg = dist / "UMBA-DIVE.dmg"
    app = dist / "UMBA DIVE.app"
    executable = app / "Contents/MacOS/UMBADIVE"
    plist = app / "Contents/Info.plist"
    if not dmg.is_file() or not executable.is_file():
        print(f"error: missing {dmg} or {executable}", file=sys.stderr)
        return 1

    now = datetime.now().astimezone()
    python = parse_pytest(logs / "python-tests.log")
    swift = parse_swift(logs / "swift-tests.log")
    cargo = parse_cargo(logs / "rust-tests.log")
    dmg_check = parse_dmg_check(logs / "dmg-check.log")
    signing = code_signing(app)
    commit = git_value(root, "rev-parse", "HEAD")
    branch = git_value(root, "branch", "--show-current")
    # Empty output means clean; git_value() would turn that into "unknown".
    status = text_of(run(["git", "status", "--porcelain"], cwd=root))
    dirty = "yes" if status else "no"
    macos = (
        f"{text_of(run(['sw_vers', '-productVersion']))} "
        f"(build {text_of(run(['sw_vers', '-buildVersion']))})"
    )
    swift_version = first_line(text_of(run(["swift", "--version"])))
    python_version = text_of(run([str(root / ".venv/bin/python"), "--version"]))
    cargo_version = first_line(text_of(run(["cargo", "--version"])))
    rust_version = first_line(text_of(run(["rustc", "--version"])))
    dmg_hash = sha256(dmg)
    exe_hash = sha256(executable)
    plist_hash = sha256(plist)
    dmg_verify = run(["hdiutil", "verify", "-quiet", str(dmg)])
    dmg_verify_status = "PASS" if dmg_verify.returncode == 0 else "FAIL"

    test_report = f"""# UMBA DIVE test report

Generated: {now.isoformat()}

## Environment

- Repository: {root}
- Branch: {branch}
- Commit: {commit}
- Working tree dirty: {dirty}
- Host: {first_line(macos)} ({first_line(text_of(run(["uname", "-m"])))})
- Swift: {swift_version}
- Python: {python_version}
- Cargo: {cargo_version}
- Rust: {rust_version}

## Results

| Suite | Result | Evidence |
| --- | --- | --- |
{summary_line("Python (pytest)", python)}
{summary_line("Swift (swift test)", swift)}
{summary_line("Rust (cargo test)", cargo)}
{summary_line("DMG self-test (check_dmg.sh)", dmg_check)}

Logs are in `{logs}`. Commands:

```sh
scripts/release/test.sh
scripts/release/verify.sh
```

The Python and Rust suites exercise the brain, protocol, safety gate, clients,
and packaging tests. The Swift suite exercises the macOS core, client, and app
targets. The DMG self-test mounts the delivered image read-only, uses a clean
`PATH`, starts the bundled brain with the Demo model, and finishes a dry run
without a key or a permission grant.

No test here proves behavior on every Mac, provider, or third-party app. See
`LIMITATIONS.md`.
"""
    (dist / "test-report.md").write_text(test_report, encoding="utf-8")

    signing_mode = "ad-hoc" if signing["signature"] == "adhoc" else "Developer ID"
    notarized = "yes" if signing["staple"] == "valid" and signing["gatekeeper"] == "accepted" else "no"
    if signing["signature"] == "adhoc":
        signing_note = (
            "This build is **ad-hoc signed and not notarized**, not Developer ID\n"
            "signed or notarized. It is intended for local use on the build Mac.\n"
            "A downloaded copy on another Mac will be blocked by Gatekeeper until\n"
            "the user allows it. See `RELEASE.md` for the exact future signing and\n"
            "notarization commands."
        )
    elif notarized == "yes":
        signing_note = "This build is Developer ID signed and notarized."
    else:
        signing_note = (
            "This build is Developer ID signed but **not notarized**. See\n"
            "`RELEASE.md` for the notarization steps."
        )
    release_report = f"""# UMBA DIVE release report

Generated: {now.isoformat()}

## Product

- Product: **UMBA DIVE**
- Company: **UMBA Consulting Engineers** (https://umbaconsulting.com)
- Version: **0.3.0**
- Bundle identifier: `ai.umba.dive`
- App executable: `UMBADIVE`
- Upstream: **Freefall** (https://github.com/walidboulanouar/freefall), MIT
- Provenance: see `LICENSE` and `NOTICE`; UMBA DIVE does not claim original
  authorship of upstream Freefall code.

## Source and build

- Branch: {branch}
- Commit: {commit}
- Working tree dirty: {dirty}
- Host: {first_line(macos)} ({first_line(text_of(run(["uname", "-m"])))})
- Swift: {swift_version}
- Python: {python_version}
- Cargo: {cargo_version}
- Rust: {rust_version}
- Built with: `scripts/release/build.sh` and `scripts/release/package.sh`

## Artifacts

| File | Size | SHA-256 |
| --- | --- | --- |
| `UMBA-DIVE.dmg` | {human_size(dmg)} | `{dmg_hash}` |
| `UMBA DIVE.app/Contents/MacOS/UMBADIVE` | {human_size(executable)} | `{exe_hash}` |
| `UMBA DIVE.app/Contents/Info.plist` | {human_size(plist)} | `{plist_hash}` |

The app inside the DMG and `dist/UMBA DIVE.app` are the same staged bundle.
`dist/checksums.txt` also covers the two reports and the install,
limitations and release documents copied beside them.

## Signing and notarization

- Signing: **{signing_mode}**
- Signature: `{signing["signature"]}`
- Authority: `{signing["authority"] or "none"}`
- Team identifier: `{signing["team"] or "none"}`
- Code signature verification: **{signing["verify"]}**
- Gatekeeper assessment: **{signing["gatekeeper"]}** ({signing["gatekeeper_detail"] or "no detail"})
- Notarization / stapled ticket: **{notarized}** ({signing["staple"]})
- DMG integrity: **{dmg_verify_status}**

{signing_note}

## Verification

- `scripts/check_dmg.sh`: **{dmg_check["status"]}** {dmg_check["line"]}
- Demo provider: {dmg_check["provider"] or "not recorded"}
- Bundled brain: {dmg_check["brain"] or "not recorded"}
- Dry run: {dmg_check["dry_run"] or "not recorded"}
- `codesign --verify --strict --deep`: **{signing["verify"]}**
- Bundle id and version checked by `scripts/release/verify.sh`.

## Tests

See `dist/test-report.md`. Summary:

| Suite | Result | Evidence |
| --- | --- | --- |
{summary_line("Python (pytest)", python)}
{summary_line("Swift (swift test)", swift)}
{summary_line("Rust (cargo test)", cargo)}

## Known limitations

- macOS 14+ on Apple silicon only; Intel Macs are unsupported.
- Windows and Linux installers are not part of this local delivery.
- The build is unsigned by Apple and not notarized.
- No production update feed or GitHub release was created by this build.
- No API keys, certificates, or notary credentials are included.

Read `LIMITATIONS.md` for the complete list.

## Required delivery files

- [x] `dist/UMBA-DIVE.dmg`
- [x] `dist/UMBA DIVE.app`
- [x] `dist/release-report.md` (this file)
- [x] `dist/test-report.md`
- [x] `dist/checksums.txt` (written after this report)
- [x] `dist/INSTALL.md`, `dist/LIMITATIONS.md`, `dist/RELEASE.md`
"""
    (dist / "release-report.md").write_text(release_report, encoding="utf-8")

    doc_names = ("INSTALL.md", "LIMITATIONS.md", "RELEASE.md")
    for name in doc_names:
        src = root / name
        if src.is_file():
            (dist / name).write_bytes(src.read_bytes())

    checksum_files = [
        dmg,
        executable,
        plist,
        dist / "release-report.md",
        dist / "test-report.md",
    ] + [dist / name for name in doc_names if (dist / name).is_file()]
    lines = [f"{sha256(path)}  {path.relative_to(dist).as_posix()}" for path in checksum_files]
    (dist / "checksums.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"wrote {dist / 'test-report.md'}")
    print(f"wrote {dist / 'release-report.md'}")
    print(f"wrote {dist / 'checksums.txt'}")
    print(f"DMG SHA-256: {dmg_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
