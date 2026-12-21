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

Also required: one structurally valid SPDX 2.3 document per platform
(umbadive-sbom-macos.spdx.json, umbadive-sbom-linux.spdx.json,
umbadive-sbom-windows.spdx.json) and SHA256SUMS. Optional: umbadive.rb.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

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
SBOM_PLATFORMS = {
    "umbadive-sbom-macos.spdx.json": "macos",
    "umbadive-sbom-linux.spdx.json": "linux",
    "umbadive-sbom-windows.spdx.json": "windows",
}
SBOM_FILES = tuple(SBOM_PLATFORMS)
ALLOWED = frozenset(INSTALLERS + SBOM_FILES + ("umbadive.rb", "SHA256SUMS"))
SPDX_NAMESPACE_PATH = "/ivonexauce/UMBA-DIVE/sbom/"
SPDX_VERSION_RE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._+-]*$")
SPDX_CREATED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
PKG_REQUIRED = (
    "SPDXID",
    "name",
    "versionInfo",
    "downloadLocation",
    "licenseConcluded",
    "licenseDeclared",
    "copyrightText",
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _nonempty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def valid_spdx(path: Path) -> list[str]:
    """Strict structural validation of an SPDX 2.3 JSON document.

    The release SBOMs describe packages without file analysis, so every package
    must set filesAnalyzed=false, must omit licenseInfoFromFiles, and must use
    the SPDX 2.3 field names (name, versionInfo, downloadLocation, ...).
    """
    label = path.name
    problems: list[str] = []
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"SBOM {label} is not valid JSON: {exc}"]
    if not isinstance(doc, dict):
        return [f"SBOM {label} root is not a JSON object"]
    if doc.get("spdxVersion") != "SPDX-2.3":
        problems.append(f"SBOM {label}: spdxVersion is not SPDX-2.3")
    if doc.get("dataLicense") != "CC0-1.0":
        problems.append(f"SBOM {label}: dataLicense is not CC0-1.0")
    if doc.get("SPDXID") != "SPDXRef-DOCUMENT":
        problems.append(f"SBOM {label}: SPDXID is not SPDXRef-DOCUMENT")
    if not _nonempty_str(doc.get("name")):
        problems.append(f"SBOM {label}: missing document name")
    namespace = doc.get("documentNamespace")
    expected_platform = SBOM_PLATFORMS.get(path.name)
    if not _nonempty_str(namespace):
        problems.append(f"SBOM {label}: missing documentNamespace")
    else:
        try:
            parsed_ns = urlsplit(namespace)
            ns_port = parsed_ns.port
        except ValueError as exc:
            problems.append(f"SBOM {label}: malformed documentNamespace ({exc})")
        else:
            if parsed_ns.scheme != "https":
                problems.append(f"SBOM {label}: documentNamespace scheme is not https")
            if parsed_ns.username is not None or parsed_ns.password is not None or "@" in parsed_ns.netloc:
                problems.append(f"SBOM {label}: documentNamespace has credentials")
            if ns_port is not None:
                problems.append(f"SBOM {label}: documentNamespace has a port")
            if parsed_ns.hostname != "github.com":
                problems.append(f"SBOM {label}: documentNamespace host is not github.com")
            if not parsed_ns.path.startswith(SPDX_NAMESPACE_PATH):
                problems.append(f"SBOM {label}: documentNamespace has an unexpected path prefix")
            if parsed_ns.query or parsed_ns.fragment:
                problems.append(f"SBOM {label}: documentNamespace has query/fragment")
            if expected_platform is not None:
                scoped_prefix = f"{SPDX_NAMESPACE_PATH}{expected_platform}/v"
                if not parsed_ns.path.startswith(scoped_prefix):
                    problems.append(f"SBOM {label}: documentNamespace is not scoped to {expected_platform}")
                elif not SPDX_VERSION_RE.fullmatch(parsed_ns.path[len(scoped_prefix) :]):
                    problems.append(f"SBOM {label}: documentNamespace has no valid release version")
    creation = doc.get("creationInfo")
    if not isinstance(creation, dict):
        problems.append(f"SBOM {label}: missing creationInfo")
    else:
        created = creation.get("created")
        if not isinstance(created, str) or not SPDX_CREATED_RE.fullmatch(created):
            problems.append(f"SBOM {label}: creationInfo.created is not an ISO-8601 UTC timestamp")
        creators = creation.get("creators")
        if not isinstance(creators, list) or not creators or not all(_nonempty_str(c) for c in creators):
            problems.append(f"SBOM {label}: creationInfo.creators must be a non-empty list of strings")

    package_ids: set[str] = set()
    packages = doc.get("packages")
    if not isinstance(packages, list) or not packages:
        problems.append(f"SBOM {label}: has no packages")
    else:
        for index, pkg in enumerate(packages, 1):
            if not isinstance(pkg, dict):
                problems.append(f"SBOM {label}: package {index} is not an object")
                continue
            missing = [key for key in PKG_REQUIRED if key not in pkg]
            if missing:
                problems.append(f"SBOM {label}: package {index} missing {', '.join(missing)}")
            for key in PKG_REQUIRED:
                if key in pkg and not _nonempty_str(pkg[key]):
                    problems.append(f"SBOM {label}: package {index} {key} is not a non-empty string")
            spdx_id = pkg.get("SPDXID")
            if isinstance(spdx_id, str):
                if not spdx_id.startswith("SPDXRef-") or spdx_id == "SPDXRef-DOCUMENT":
                    problems.append(f"SBOM {label}: package {index} has invalid SPDXID {spdx_id!r}")
                elif spdx_id in package_ids:
                    problems.append(f"SBOM {label}: duplicate package SPDXID {spdx_id!r}")
                package_ids.add(spdx_id)
            if pkg.get("filesAnalyzed") is not False:
                problems.append(f"SBOM {label}: package {index} must set filesAnalyzed to false")
            if pkg.get("filesAnalyzed") is False and "licenseInfoFromFiles" in pkg:
                problems.append(
                    f"SBOM {label}: package {index} must omit licenseInfoFromFiles when filesAnalyzed is false"
                )
            for legacy in ("packageName", "packageVersion", "packageDownloadLocation"):
                if legacy in pkg:
                    problems.append(f"SBOM {label}: package {index} uses non-SPDX field {legacy}")

    described: set[str] = set()
    relationships = doc.get("relationships")
    if not isinstance(relationships, list) or not relationships:
        problems.append(f"SBOM {label}: has no relationships")
    else:
        for index, rel in enumerate(relationships, 1):
            if not isinstance(rel, dict):
                problems.append(f"SBOM {label}: relationship {index} is not an object")
                continue
            for key in ("spdxElementId", "relationship", "relatedSpdxElement"):
                if not _nonempty_str(rel.get(key)):
                    problems.append(f"SBOM {label}: relationship {index} missing {key}")
            if rel.get("spdxElementId") == "SPDXRef-DOCUMENT" and rel.get("relationship") == "DESCRIBES":
                related = rel.get("relatedSpdxElement")
                if isinstance(related, str) and related in package_ids:
                    described.add(related)
                else:
                    problems.append(f"SBOM {label}: DESCRIBES relationship names unknown package {related!r}")
        undescribed = sorted(package_ids - described)
        if undescribed:
            problems.append(f"SBOM {label}: DESCRIBES relationship missing for {', '.join(undescribed)}")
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
                out.append(f"installer {name} is {size} bytes, below the {floor}-byte minimum")

    if "SHA256SUMS" not in names:
        return out + ["SHA256SUMS is missing"]

    # Every platform must ship its own structurally valid SPDX 2.3 document.
    for sbom in SBOM_FILES:
        if sbom not in names:
            out.append(f"SBOM {sbom} is missing")
        else:
            out.extend(valid_spdx(dist / sbom))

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
