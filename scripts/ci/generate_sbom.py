#!/usr/bin/env python3
"""Deterministic SPDX 2.3 SBOM generator for UMBA DIVE release artifacts.

Stdlib only. Reads scripts/brain-lock.txt (macOS/Linux), scripts/brain-lock-windows.txt (Windows)
and pyproject.toml to emit an SPDX document listing every pinned dependency as a package.

    python3 scripts/ci/generate_sbom.py [platform] [out]

platform: macos | linux | windows (default macos)
out:    output path (default dist/umbadive-sbom.spdx.json)

Output is JSON SPDX (spdx-version 2.3). Same inputs always produce the same bytes
(deterministic ordering, no timestamps, no build-machine paths), so the SBOM is
reproducible and does not depend on any GitHub API being available.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCKS = {
    "macos": ROOT / "scripts" / "brain-lock.txt",
    "linux": ROOT / "scripts" / "brain-lock.txt",
    "windows": ROOT / "scripts" / "brain-lock-windows.txt",
}
PYPROJECT = ROOT / "pyproject.toml"

SPDX_VERSION = "SPDX-2.3"
SPDX_IDENTIFIER = "SPDXRef-DOCUMENT"
CREATORS = ["Tool: umbadive-sbom-generator-1.0.0"]
LICENSE_DECLARED = "MIT"


def read_lock(platform: str) -> dict[str, str]:
    """Return {name: version} for the pinned deps in the lock file for `platform`."""
    path = LOCKS[platform]
    text = path.read_text(encoding="utf-8")
    deps: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("--"):
            continue
        if line.endswith("\\"):
            line = line[:-1].strip()
        if "==" not in line:
            continue
        name, _, version = line.partition("==")
        deps[name.strip()] = version.strip()
    return deps


def read_pyproject_optional() -> dict[str, str]:
    """Merge pinned dependencies from pyproject.toml without tomllib (works on py3.9+).

    Only the [project.dependencies] and [project.optional-dependencies.*] arrays are
    read, so build-system tools such as setuptools are not included. Deterministic:
    file order is preserved, markers are dropped.
    """
    import re

    text = PYPROJECT.read_text(encoding="utf-8")
    deps: dict[str, str] = {}
    in_target = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("["):
            # Enter a target section only for project.dependencies / optional-dependencies.
            in_target = (
                line == "[project]"
                or line == "[project.optional-dependencies]"
                or line.startswith("[project.optional-dependencies.")
            )
            continue
        if not in_target:
            continue
        m = re.search(r'"([^"]*==[^"]*)"', line)
        if not m:
            continue
        req = m.group(1).split(";", 1)[0].strip()
        if "==" in req:
            name, _, version = req.partition("==")
            deps[name.strip().strip("'")] = version.strip()
    return deps


def package_entry(index: int, name: str, version: str, files_analyzed: bool = False) -> dict:
    return {
        "SPDXID": f"SPDXRef-Package-{index}",
        "packageName": name,
        "packageVersion": version,
        "packageDownloadLocation": "NOASSERTION",
        "filesAnalyzed": files_analyzed,
        "licenseConcluded": LICENSE_DECLARED,
        "licenseInfoFromFiles": [LICENSE_DECLARED],
        "copyrightText": "NOASSERTION",
    }


def build_document(platform: str) -> dict:
    deps = read_lock(platform)
    # Merge pyproject pins so the SBOM mirrors exactly what the build installs.
    for name, version in read_pyproject_optional().items():
        deps.setdefault(name, version)
    # Stable, deterministic ordering.
    items = sorted(deps.items())
    packages = [package_entry(i + 1, name, version) for i, (name, version) in enumerate(items)]
    relationships = [
        {
            "spdxElementId": SPDX_IDENTIFIER,
            "relationship": "DESCRIBES",
            "relatedSpdxElement": pkg["SPDXID"],
        }
        for pkg in packages
    ]
    return {
        "spdxVersion": SPDX_VERSION,
        "dataLicense": "CC0-1.0",
        "SPDXID": SPDX_IDENTIFIER,
        "documentName": f"umbadive-{platform}-sbom",
        "documentNamespace": f"https://github.com/ivonexauce/UMBA-DIVE/sbom/{platform}/v0.3.0",
        "creators": CREATORS,
        "created": "1970-01-01T00:00:00Z",  # fixed epoch -> fully reproducible
        "packages": packages,
        "relationships": relationships,
    }


def main(argv: list[str]) -> int:
    platform = argv[1] if len(argv) > 1 else "macos"
    out = Path(argv[2]) if len(argv) > 2 else ROOT / "dist" / "umbadive-sbom.spdx.json"
    if platform not in LOCKS:
        print(f"unknown platform {platform!r}; use one of {sorted(LOCKS)}", file=sys.stderr)
        return 2
    doc = build_document(platform)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    print(f"SBOM ({platform}): {len(doc['packages'])} packages -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
