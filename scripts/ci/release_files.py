"""Check the release folder before anything is attested or uploaded. Stdlib only.

    python3 scripts/ci/release_files.py <dist-dir>

A release carries only the files below. The check fails when the folder holds
any other file or a subfolder, when any mandatory installer is missing or too
small, when the SBOM is missing/invalid, or when SHA256SUMS does not list
exactly the other files with their SHA-256, so nothing else (README images,
logs, build leftovers) can reach a release.

Mandatory installers (all three platforms must be present):
    UMBA-DIVE.dmg
    UMBA-DIVE-linux-x86_64.AppImage
    UMBA-DIVE-windows-x64.msi

Also required: umbadive-sbom.spdx.json and SHA256SUMS. Optional: umbadive.rb.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

INSTALLERS = (
    "UMBA-DIVE.dmg",
    "UMBA-DIVE-linux-x86_64.AppImage",
    "UMBA-DIVE-windows-x64.msi",
)
# Minimum byte size per installer, to catch empty/placeholder builds before
# anything is attested or uploaded. Real installers are far larger; these
# floors only guard against a build step silently producing a zero-byte file.
MIN_SIZE = {
    "UMBA-DIVE.dmg": 1_000_000,
    "UMBA-DIVE-linux-x86_64.AppImage": 1_000_000,
    "UMBA-DIVE-windows-x64.msi": 1_000_000,
}
ALLOWED = frozenset(INSTALLERS + ("umbadive.rb", "umbadive-sbom.spdx.json", "SHA256SUMS"))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def valid_spdx(path: Path) -> list[str]:
    """Lightweight structural validation of an SPDX 2.3 JSON document."""
    problems: list[str] = []
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"SBOM is not valid JSON: {exc}"]
    if doc.get("spdxVersion") != "SPDX-2.3":
        problems.append("SBOM spdxVersion is not SPDX-2.3")
    if doc.get("SPDXID") != "SPDXRef-DOCUMENT":
        problems.append("SBOM SPDXID is not SPDXRef-DOCUMENT")
    if not isinstance(doc.get("packages"), list) or not doc["packages"]:
        problems.append("SBOM has no packages")
    else:
        for pkg in doc["packages"]:
            for key in ("SPDXID", "packageName", "packageVersion"):
                if key not in pkg:
                    problems.append(f"SBOM package missing {key}")
                    break
    if not isinstance(doc.get("relationships"), list):
        problems.append("SBOM has no relationships")
    return problems


def problems(dist: Path) -> list[str]:
    if not dist.is_dir():
        return [f"{dist} is not a folder"]
    found = sorted(dist.iterdir())
    out = [f"not a release file: {p.name}" for p in found if p.name not in ALLOWED or not p.is_file()]
    names = {p.name for p in found if p.is_file()}

    # Mandatory installers: all three must exist and clear the minimum size.
    missing_installers = [n for n in INSTALLERS if n not in names]
    if missing_installers:
        out.append("missing installer(s): " + ", ".join(missing_installers))
    for name in INSTALLERS:
        if name in names:
            size = (dist / name).stat().st_size
            floor = MIN_SIZE[name]
            if size < floor:
                out.append(
                    f"installer {name} is {size} bytes, below the {floor}-byte minimum"
                )

    if "SHA256SUMS" not in names:
        return out + ["SHA256SUMS is missing"]

    # SBOM must exist and be structurally valid SPDX.
    if "umbadive-sbom.spdx.json" not in names:
        out.append("SBOM umbadive-sbom.spdx.json is missing")
    else:
        out.extend(valid_spdx(dist / "umbadive-sbom.spdx.json"))

    listed: dict[str, str] = {}
    for line in (dist / "SHA256SUMS").read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        digest, _, name = line.partition(" ")
        listed[name.strip().lstrip("*")] = digest

    # Every released file (except SHA256SUMS itself) must be listed with the
    # exact digest; nothing listed that isn't present.
    for name in sorted((names - {"SHA256SUMS"}) | set(listed)):
        if name not in listed:
            out.append(f"SHA256SUMS does not list {name}")
        elif name not in names:
            out.append(f"SHA256SUMS lists {name}, which is not in the release")
        elif listed[name] != sha256(dist / name):
            out.append(f"SHA256SUMS has the wrong SHA-256 for {name}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    found = problems(Path(argv[1]))
    for p in found:
        print(f"::error::{p}")
    if found:
        print(
            f"release files: only {', '.join(sorted(ALLOWED))} may be released",
            file=sys.stderr,
        )
        return 1
    print("release files: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
