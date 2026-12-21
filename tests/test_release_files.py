"""scripts/ci/release_files.py: only installers, the cask, the SBOM and
SHA256SUMS reach a release, and release.yml checks dist/ before uploading it.

A release now requires all three platform installers, each above a minimum
size, a valid SPDX SBOM and an exact SHA256SUMS.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("release_files", ROOT / "scripts" / "ci" / "release_files.py")
release_files = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release_files)

SBOM_SPEC = importlib.util.spec_from_file_location("generate_sbom", ROOT / "scripts" / "ci" / "generate_sbom.py")
generate_sbom = importlib.util.module_from_spec(SBOM_SPEC)
SBOM_SPEC.loader.exec_module(generate_sbom)


def write(path: Path, content: bytes) -> None:
    path.write_bytes(content)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_sums(dist: Path, names: list[str] | None = None) -> None:
    names = names or [p.name for p in dist.iterdir() if p.name != "SHA256SUMS"]
    write(
        dist / "SHA256SUMS",
        "".join(f"{sha(dist / n)}  {n}\n" for n in sorted(names)).encode(),
    )


# Build a dist dir holding only the given installers (each above the minimum
# size) plus, optionally, extra non-installer files. Callers then add the SBOM
# and rewrite SHA256SUMS exactly as a release would.
def base_dist(tmp_path: Path, installers: list[str], extras: dict[str, bytes] | None = None) -> Path:
    dist = tmp_path / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    for name in installers:
        write(dist / name, b"x" * (release_files.MIN_SIZE[name] + 1))
    for name, content in (extras or {}).items():
        write(dist / name, content)
    write_sums(dist, installers)
    return dist


FULL = [
    "UMBA-DIVE.dmg",
    "UMBA-DIVE-linux-x86_64.AppImage",
    "UMBA-DIVE-windows-x64.msi",
]
FULL_WITH_SBOM = FULL + ["umbadive-sbom.spdx.json"]


def good_sbom() -> bytes:
    return json.dumps(
        {
            "spdxVersion": "SPDX-2.3",
            "SPDXID": "SPDXRef-DOCUMENT",
            "packages": [
                {
                    "SPDXID": "SPDXRef-Package-1",
                    "packageName": "mcp",
                    "packageVersion": "1.30.0",
                }
            ],
            "relationships": [
                {
                    "spdxElementId": "SPDXRef-DOCUMENT",
                    "relationship": "DESCRIBES",
                    "relatedSpdxElement": "SPDXRef-Package-1",
                }
            ],
        }
    ).encode()


def full_ok(tmp_path: Path) -> Path:
    dist = base_dist(tmp_path, FULL, {"umbadive.rb": b"cask"})
    write(dist / "umbadive-sbom.spdx.json", good_sbom())
    write_sums(dist, FULL_WITH_SBOM + ["umbadive.rb"])
    return dist


def test_the_expected_release_passes(tmp_path, capsys):
    dist = full_ok(tmp_path)
    sums = {n.name: sha(n) for n in dist.iterdir() if n.name != "SHA256SUMS"}
    write(dist / "SHA256SUMS", "".join(f"{h}  {n}\n" for n, h in sorted(sums.items())).encode())
    assert release_files.problems(dist) == []
    assert release_files.main(["x", str(dist)]) == 0
    assert "release files: ok" in capsys.readouterr().out


def test_all_three_installers_required(tmp_path):
    # One installer is no longer enough: all three platforms are mandatory.
    for i, subset in enumerate(
        [
            ["UMBA-DIVE.dmg"],
            ["UMBA-DIVE.dmg", "UMBA-DIVE-linux-x86_64.AppImage"],
            ["UMBA-DIVE.dmg", "UMBA-DIVE-windows-x64.msi"],
        ]
    ):
        dist = base_dist(tmp_path / f"sub{i}", subset)
        write(dist / "umbadive-sbom.spdx.json", good_sbom())
        write_sums(dist, subset + ["umbadive-sbom.spdx.json"])
        assert "missing installer(s)" in " ".join(release_files.problems(dist)), subset
        assert release_files.main(["x", str(dist)]) == 1


def test_installer_below_minimum_size_fails(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    for name in FULL:
        write(dist / name, b"x" * 100)
    write(dist / "umbadive-sbom.spdx.json", good_sbom())
    write_sums(dist, FULL + ["umbadive-sbom.spdx.json"])
    problems = release_files.problems(dist)
    assert any("below the" in p and "minimum" in p for p in problems), problems
    assert release_files.main(["x", str(dist)]) == 1


def test_sbom_required_and_valid(tmp_path):
    dist = base_dist(tmp_path, FULL)
    # no SBOM
    assert "SBOM umbadive-sbom.spdx.json is missing" in release_files.problems(dist)
    # invalid SBOM
    write(dist / "umbadive-sbom.spdx.json", b"{not json")
    assert any("SBOM" in p for p in release_files.problems(dist)), release_files.problems(dist)
    # valid SBOM
    write(dist / "umbadive-sbom.spdx.json", good_sbom())
    write_sums(dist, FULL + ["umbadive-sbom.spdx.json"])
    assert release_files.problems(dist) == [], release_files.problems(dist)


def test_any_other_file_fails(tmp_path, capsys):
    dist = full_ok(tmp_path)
    write(dist / "build.log", b"log")
    assert "not a release file: build.log" in release_files.problems(dist)
    assert release_files.main(["x", str(dist)]) == 1


def test_a_subfolder_fails(tmp_path):
    dist = full_ok(tmp_path)
    (dist / "assets").mkdir()
    assert "not a release file: assets" in release_files.problems(dist)


def test_no_installer_fails(tmp_path):
    dist = base_dist(tmp_path, [])
    assert "missing installer(s)" in " ".join(release_files.problems(dist))


def test_sha256sums_must_match_the_files_exactly(tmp_path):
    dist = full_ok(tmp_path)
    sums = {n.name: sha(n) for n in dist.iterdir() if n.name != "SHA256SUMS"}
    del sums["UMBA-DIVE-windows-x64.msi"]
    write(dist / "SHA256SUMS", "".join(f"{h}  {n}\n" for n, h in sorted(sums.items())).encode())
    assert "SHA256SUMS does not list UMBA-DIVE-windows-x64.msi" in release_files.problems(dist)
    wrong = dict(sums, **{"UMBA-DIVE.dmg": "0" * 64})
    write(dist / "SHA256SUMS", "".join(f"{h}  {n}\n" for n, h in sorted(wrong.items())).encode())
    assert "SHA256SUMS has the wrong SHA-256 for UMBA-DIVE.dmg" in release_files.problems(dist)
    # Ghost: listed in SHA256SUMS but not present in the release.
    (dist / "umbadive.rb").unlink()
    ghost = {k: v for k, v in sums.items() if k != "umbadive.rb"}
    ghost["umbadive.rb"] = "0" * 64
    write(dist / "SHA256SUMS", "".join(f"{h}  {n}\n" for n, h in sorted(ghost.items())).encode())
    assert "SHA256SUMS lists umbadive.rb, which is not in the release" in release_files.problems(dist)
    (dist / "SHA256SUMS").unlink()
    assert "SHA256SUMS is missing" in release_files.problems(dist)


def test_binary_mode_lines_are_read(tmp_path):
    dist = full_ok(tmp_path)
    text = (dist / "SHA256SUMS").read_text().replace("  ", " *")
    write(dist / "SHA256SUMS", text.encode())
    assert release_files.problems(dist) == []


def test_release_yml_releases_dist_only_after_the_check():
    job = (ROOT / ".github" / "workflows" / "release.yml").read_text().split("\n  release:\n", 1)[1]
    assert not re.search(r"(?<![\w/.-])assets/", job.replace("assets/ folder", "")), (
        "the release job must not use assets/"
    )
    check = job.index("python3 scripts/ci/release_files.py dist")
    for use in ("subject-path: dist/*", 'gh release upload "$TAG" dist/*', 'gh release create "$TAG" dist/*'):
        assert check < job.index(use), use
    assert "path: dist" in job


# ---------------------------------------------------------------- SBOM generator
def test_generate_sbom_is_deterministic(tmp_path):
    a = tmp_path / "a.json"
    b = tmp_path / "b.json"
    assert generate_sbom.main(["generate_sbom.py", "macos", str(a)]) == 0
    assert generate_sbom.main(["generate_sbom.py", "macos", str(b)]) == 0
    assert a.read_bytes() == b.read_bytes()
    doc = json.loads(a.read_text())
    assert doc["spdxVersion"] == "SPDX-2.3"
    assert doc["SPDXID"] == "SPDXRef-DOCUMENT"
    assert len(doc["packages"]) > 0
    assert all(p.get("packageName") and p.get("packageVersion") for p in doc["packages"])


def test_generate_sbom_windows_and_macos_differ(tmp_path):
    a = tmp_path / "mac.json"
    b = tmp_path / "win.json"
    generate_sbom.main(["generate_sbom.py", "macos", str(a)])
    generate_sbom.main(["generate_sbom.py", "windows", str(b)])
    assert a.read_bytes() != b.read_bytes()
    amac = {p["packageName"] for p in json.loads(a.read_text())["packages"]}
    awin = {p["packageName"] for p in json.loads(b.read_text())["packages"]}
    assert "pywin32" in awin
    assert len(amac) != len(awin) or amac != awin


def test_generate_sbom_unknown_platform_fails():
    assert generate_sbom.main(["generate_sbom.py", "solaris", "/tmp/x.json"]) == 2
