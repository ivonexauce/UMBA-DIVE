"""scripts/ci/release_files.py: only installers, the cask, the per-platform
SPDX SBOMs and SHA256SUMS reach a release, and release.yml checks dist/ before
uploading it.

A release requires all three platform installers, each above a minimum size,
three structurally valid SPDX 2.3 SBOMs and an exact SHA256SUMS. The SBOM
generator itself is covered factually: real licenses (never all MIT),
platform/marker filtering, multi-pin metadata parsing, per-platform runtimes
and components, explicit-version namespaces and reproducible output.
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

VERSION = "0.3.0"
NAMESPACE = "https://github.com/ivonexauce/UMBA-DIVE/sbom"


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
# size) plus, optionally, extra non-installer files. Callers then add the SBOMs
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
SBOMS = list(release_files.SBOM_FILES)
FULL_WITH_SBOM = FULL + SBOMS


def good_sbom(platform: str = "macos") -> bytes:
    return json.dumps(
        {
            "spdxVersion": "SPDX-2.3",
            "dataLicense": "CC0-1.0",
            "SPDXID": "SPDXRef-DOCUMENT",
            "name": f"umbadive-{platform}-sbom",
            "documentNamespace": f"{NAMESPACE}/{platform}/v{VERSION}",
            "creationInfo": {"created": "1970-01-01T00:00:00Z", "creators": ["Tool: test"]},
            "packages": [
                {
                    "SPDXID": "SPDXRef-Package-1",
                    "name": "mcp",
                    "versionInfo": "1.30.0",
                    "downloadLocation": "https://pypi.org/project/mcp/1.30.0/",
                    "filesAnalyzed": False,
                    "licenseConcluded": "MIT",
                    "licenseDeclared": "MIT",
                    "copyrightText": "NOASSERTION",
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


def write_sboms(dist: Path) -> None:
    for platform, name in zip(("macos", "linux", "windows"), SBOMS, strict=True):
        write(dist / name, good_sbom(platform))


def full_ok(tmp_path: Path) -> Path:
    dist = base_dist(tmp_path, FULL, {"umbadive.rb": b"cask"})
    write_sboms(dist)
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
        write_sboms(dist)
        write_sums(dist, subset + SBOMS)
        assert "missing installer(s)" in " ".join(release_files.problems(dist)), subset
        assert release_files.main(["x", str(dist)]) == 1


def test_installer_below_minimum_size_fails(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir(parents=True, exist_ok=True)
    for name in FULL:
        write(dist / name, b"x" * 100)
    write_sboms(dist)
    write_sums(dist, FULL_WITH_SBOM)
    problems = release_files.problems(dist)
    assert any("below the" in p and "minimum" in p for p in problems), problems
    assert release_files.main(["x", str(dist)]) == 1


def test_all_three_sboms_required_and_valid(tmp_path):
    dist = base_dist(tmp_path, FULL)
    missing = release_files.problems(dist)
    for sbom in SBOMS:
        assert f"SBOM {sbom} is missing" in missing
    # One missing SBOM is reported while the other two remain valid.
    tmp_only_mac = base_dist(tmp_path / "only-mac", FULL)
    write(tmp_only_mac / SBOMS[0], good_sbom("macos"))
    write_sums(tmp_only_mac, FULL + [SBOMS[0]])
    problems = release_files.problems(tmp_only_mac)
    assert f"SBOM {SBOMS[1]} is missing" in problems
    assert f"SBOM {SBOMS[2]} is missing" in problems
    assert not any(SBOMS[0] in p for p in problems)
    # Invalid JSON.
    write(tmp_only_mac / SBOMS[0], b"{not json")
    assert any("is not valid JSON" in p for p in release_files.problems(tmp_only_mac))
    # All three valid.
    write_sboms(dist)
    write_sums(dist, FULL_WITH_SBOM)
    assert release_files.problems(dist) == [], release_files.problems(dist)


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (lambda d: d.pop("name"), "missing document name"),
        (lambda d: d.pop("creationInfo"), "missing creationInfo"),
        (lambda d: d["creationInfo"].update(created="yesterday"), "ISO-8601"),
        (lambda d: d["creationInfo"].update(creators=[]), "creationInfo.creators"),
        (lambda d: d.update(dataLicense="MIT"), "dataLicense is not CC0-1.0"),
        (lambda d: d.update(spdxVersion="SPDX-2.2"), "spdxVersion is not SPDX-2.3"),
        (lambda d: d.update(documentNamespace=""), "missing documentNamespace"),
        (
            lambda d: d.update(documentNamespace=f"https://evil.example/ivonexauce/UMBA-DIVE/sbom/macos/v{VERSION}"),
            "host is not github.com",
        ),
        (
            lambda d: d.update(documentNamespace=f"http://github.com/ivonexauce/UMBA-DIVE/sbom/macos/v{VERSION}"),
            "scheme is not https",
        ),
        (
            lambda d: d.update(documentNamespace=f"{NAMESPACE}/macos/v"),
            "no valid release version",
        ),
        (
            lambda d: d.update(documentNamespace=f"{NAMESPACE}/linux/v{VERSION}"),
            "not scoped to macos",
        ),
        (
            lambda d: d["packages"][0].update(licenseInfoFromFiles=["MIT"]),
            "must omit licenseInfoFromFiles",
        ),
        (lambda d: d["packages"][0].update(filesAnalyzed=True), "must set filesAnalyzed to false"),
        (
            lambda d: d["packages"][0].update(
                packageName=d["packages"][0].pop("name"),
                packageVersion=d["packages"][0].pop("versionInfo"),
            ),
            "missing name, versionInfo",
        ),
        (lambda d: d["packages"][0].pop("licenseConcluded"), "missing licenseConcluded"),
        (lambda d: d["packages"][0].update(SPDXID="SPDXRef-DOCUMENT"), "invalid SPDXID"),
        (lambda d: d["relationships"].clear(), "has no relationships"),
        (
            lambda d: d["relationships"][0].update(relatedSpdxElement="SPDXRef-Package-9"),
            "unknown package",
        ),
        (
            lambda d: d["packages"].append(dict(d["packages"][0])),
            "duplicate package SPDXID",
        ),
    ],
)
def test_malformed_spdx_documents_are_rejected(tmp_path, mutate, expected):
    dist = full_ok(tmp_path)
    doc = json.loads(good_sbom("macos"))
    mutate(doc)
    write(dist / SBOMS[0], json.dumps(doc).encode())
    write_sums(dist)
    problems = release_files.problems(dist)
    assert any(expected in p for p in problems), (expected, problems)
    assert release_files.main(["x", str(dist)]) == 1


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


def test_release_yml_generates_all_platform_sboms_and_releases_dist_only():
    job = (ROOT / ".github" / "workflows" / "release.yml").read_text().split("\n  release:\n", 1)[1]
    assert not re.search(r"(?<![\w/.-])assets/", job.replace("assets/ folder", "")), (
        "the release job must not use assets/"
    )
    check = job.index("python3 scripts/ci/release_files.py dist")
    for use in ("subject-path: dist/*", 'gh release upload "$TAG" dist/*', 'gh release create "$TAG" dist/*'):
        assert check < job.index(use), use
    assert "path: dist" in job
    assert 'version="${TAG#v}"' in job
    for platform, sbom in zip(("macos", "linux", "windows"), SBOMS, strict=True):
        line = f'python3 scripts/ci/generate_sbom.py {platform} dist/{sbom} --version "$version"'
        assert line in job
        assert job.index(line) < check
        assert f"dist/{sbom}" in job
    assert "dependency-graph/sbom" not in job
    assert job.count("--version") == 3


# ---------------------------------------------------------------- SBOM generator
def run_sbom(tmp_path: Path, platform: str, version: str = VERSION) -> Path:
    out = tmp_path / generate_sbom.SBOM_FILENAMES[platform]
    assert generate_sbom.main(["generate_sbom.py", platform, str(out), "--version", version]) == 0
    return out


def packages_by_name(doc: dict) -> dict[str, dict]:
    return {pkg["name"]: pkg for pkg in doc["packages"]}


def test_generate_sbom_is_deterministic_and_has_spdx_23_envelope(tmp_path):
    a = run_sbom(tmp_path / "a", "macos")
    b = run_sbom(tmp_path / "b", "macos")
    assert a.read_bytes() == b.read_bytes()
    doc = json.loads(a.read_text())
    assert doc["spdxVersion"] == "SPDX-2.3"
    assert doc["dataLicense"] == "CC0-1.0"
    assert doc["SPDXID"] == "SPDXRef-DOCUMENT"
    assert doc["name"] == "umbadive-macos-sbom"
    assert doc["documentNamespace"] == f"{NAMESPACE}/macos/v{VERSION}"
    assert doc["creationInfo"] == {
        "created": "1970-01-01T00:00:00Z",
        "creators": ["Tool: umbadive-sbom-generator-1.0.0"],
    }
    # Legacy/wrong envelope keys must not come back.
    assert "documentName" not in doc
    assert "creators" not in doc and "created" not in doc

    assert len(doc["packages"]) == 58
    ids = [pkg["SPDXID"] for pkg in doc["packages"]]
    assert len(ids) == len(set(ids))
    for pkg in doc["packages"]:
        for key in (
            "SPDXID",
            "name",
            "versionInfo",
            "downloadLocation",
            "filesAnalyzed",
            "licenseConcluded",
            "licenseDeclared",
            "copyrightText",
        ):
            assert key in pkg, (pkg, key)
        assert pkg["SPDXID"].startswith("SPDXRef-Package-")
        assert pkg["filesAnalyzed"] is False
        assert "licenseInfoFromFiles" not in pkg
        assert pkg["licenseConcluded"] == pkg["licenseDeclared"]
        assert pkg["copyrightText"] == "NOASSERTION"
        assert pkg["downloadLocation"].startswith("https://")
        for legacy in ("packageName", "packageVersion", "packageDownloadLocation"):
            assert legacy not in pkg
    described = {
        rel["relatedSpdxElement"]
        for rel in doc["relationships"]
        if rel["spdxElementId"] == "SPDXRef-DOCUMENT" and rel["relationship"] == "DESCRIBES"
    }
    assert described == set(ids)
    assert release_files.valid_spdx(a) == []


def test_generate_sbom_output_is_structurally_valid_for_all_platforms(tmp_path):
    for platform in ("macos", "linux", "windows"):
        out = run_sbom(tmp_path / platform, platform)
        assert release_files.valid_spdx(out) == [], platform


def test_generate_sbom_requires_explicit_version_and_reports_clear_errors(tmp_path, capsys):
    out = tmp_path / "missing-version.json"
    assert generate_sbom.main(["generate_sbom.py", "macos", str(out)]) == 2
    assert "--version VERSION is required" in capsys.readouterr().err
    assert not out.exists()
    assert generate_sbom.main(["generate_sbom.py", "macos", str(out), "--version"]) == 2
    assert "--version requires a value" in capsys.readouterr().err
    assert generate_sbom.main(["generate_sbom.py", "solaris", str(out), "--version", VERSION]) == 2
    assert "unknown platform" in capsys.readouterr().err
    assert generate_sbom.main(["generate_sbom.py", "macos", str(out), "--version", "not a version"]) == 2
    assert "invalid release version" in capsys.readouterr().err
    assert not out.exists()


def test_generate_sbom_namespace_tracks_explicit_version(tmp_path):
    doc_a = generate_sbom.build_document("linux", "0.3.0")
    doc_b = generate_sbom.build_document("linux", "1.2.3")
    assert doc_a["documentNamespace"] == f"{NAMESPACE}/linux/v0.3.0"
    assert doc_b["documentNamespace"] == f"{NAMESPACE}/linux/v1.2.3"
    assert doc_a["documentNamespace"] != doc_b["documentNamespace"]
    for platform in ("macos", "linux", "windows"):
        assert generate_sbom.build_document(platform, "1.2.3")["documentNamespace"].endswith(f"/{platform}/v1.2.3")


def test_generate_sbom_licenses_are_accurate_and_unknowns_are_noassertion(tmp_path, monkeypatch):
    doc = json.loads(run_sbom(tmp_path, "macos").read_text())
    pkgs = packages_by_name(doc)
    # Previously every package was declared MIT. These are the verified SPDX
    # expressions from pinned PyPI metadata, not a blanket license.
    assert pkgs["cryptography"]["licenseConcluded"] == "Apache-2.0 OR BSD-3-Clause"
    assert pkgs["cryptography"]["licenseConcluded"] != "MIT"
    assert pkgs["certifi"]["licenseConcluded"] == "MPL-2.0"
    assert pkgs["certifi"]["licenseConcluded"] != "MIT"
    assert pkgs["numpy"]["licenseConcluded"] == "BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0"
    assert pkgs["pillow"]["licenseConcluded"] == "MIT-CMU"
    assert pkgs["cffi"]["licenseConcluded"] == "MIT-0"
    assert pkgs["typing-extensions"]["licenseConcluded"] == "PSF-2.0"
    assert pkgs["pyobjc-core"]["licenseConcluded"] == "MIT"
    assert len({pkg["licenseConcluded"] for pkg in doc["packages"]}) > 1
    assert not all(pkg["licenseConcluded"] == "MIT" for pkg in doc["packages"])

    # Unknown packages are never guessed as MIT (or any other license).
    assert generate_sbom.license_for("definitely-not-a-real-distribution") == "NOASSERTION"
    monkeypatch.delitem(generate_sbom.PYTHON_LICENSES, "mcp")
    fallback = packages_by_name(generate_sbom.build_document("linux", VERSION))
    assert fallback["mcp"]["licenseConcluded"] == "NOASSERTION"
    assert fallback["mcp"]["licenseDeclared"] == "NOASSERTION"


def test_generate_sbom_filters_platform_markers_extras_dev_and_build_tools(tmp_path):
    docs = {
        platform: packages_by_name(json.loads(run_sbom(tmp_path / "d", platform).read_text()))
        for platform in ("macos", "linux", "windows")
    }
    macos, linux, windows = docs["macos"], docs["linux"], docs["windows"]

    # Base runtime dependencies are on every platform.
    for common in ("mcp", "cryptography", "httpx", "anyio", "websockets", "pillow", "mss", "msgpack"):
        assert common in macos and common in linux and common in windows, common

    # pywin32 is Windows-only; pyobjc-* are macOS-only.
    assert "pywin32" in windows
    assert "pywin32" not in macos and "pywin32" not in linux
    pyobjc = [name for name in macos if name.startswith("pyobjc-")]
    assert len(pyobjc) == 9
    assert not any(name.startswith("pyobjc-") for name in linux)
    assert not any(name.startswith("pyobjc-") for name in windows)

    # local-stt (macOS DMG) ships with its Python-version-gated pins; Linux and
    # Windows install base dependencies only.
    local_stt = {
        "onnx-asr",
        "onnxruntime",
        "numpy",
        "flatbuffers",
        "protobuf",
        "sympy",
        "mpmath",
        "coloredlogs",
        "humanfriendly",
        "packaging",
    }
    assert local_stt <= set(macos)
    assert not local_stt & set(linux)
    assert not local_stt & set(windows)

    # The voice extra is not enabled by any release artifact.
    assert "sounddevice" not in macos
    assert "sounddevice" not in linux and "sounddevice" not in windows

    # dev/test packages and build-only tools pruned from the shipped runtime
    # must never be listed.
    for excluded in ("pytest", "iniconfig", "pluggy", "pygments", "coverage", "setuptools", "pip"):
        assert excluded not in macos and excluded not in linux and excluded not in windows, excluded


def test_generate_sbom_parses_every_pin_including_multi_pin_lines_and_locks():
    groups = generate_sbom.project_dependency_groups(ROOT)
    # These dev packages share one physical line in pyproject.toml; tomllib
    # must return all six entries, not a line-wise subset.
    dev = groups["optional:dev"]
    assert set(dev) == {
        "pytest==9.2.0",
        "iniconfig==2.3.1",
        "packaging==26.4",
        "pluggy==1.7.0",
        "pygments==2.21.0",
        "coverage==7.18.0",
    }
    env = generate_sbom.platform_environment("linux", ROOT)
    parsed_dev = generate_sbom._pins_from_requirements(dev, env, "dev")
    assert parsed_dev == {
        "pytest": "9.2.0",
        "iniconfig": "2.3.1",
        "packaging": "26.4",
        "pluggy": "1.7.0",
        "pygments": "2.21.0",
        "coverage": "7.18.0",
    }

    macos_pins = generate_sbom.runtime_python_pins("macos", ROOT)
    assert len(macos_pins) == 53
    assert macos_pins["mcp"] == "1.30.0"
    assert macos_pins["onnxruntime"] == "1.23.2"
    assert macos_pins["packaging"] == "26.4"
    assert "setuptools" not in macos_pins
    mac_lock = generate_sbom.parse_lock_pins(ROOT / "scripts" / "brain-lock.txt")
    assert len(mac_lock) == 54
    assert mac_lock["setuptools"] == "84.2.1"
    assert {k: v for k, v in mac_lock.items() if k != "setuptools"} == macos_pins

    win_pins = generate_sbom.runtime_python_pins("windows", ROOT)
    assert len(win_pins) == 35
    assert win_pins["pywin32"] == "312"
    assert "setuptools" not in win_pins
    win_lock = generate_sbom.parse_lock_pins(ROOT / "scripts" / "brain-lock-windows.txt")
    assert len(win_lock) == 36
    assert {k: v for k, v in win_lock.items() if k != "setuptools"} == win_pins

    linux_pins = generate_sbom.runtime_python_pins("linux", ROOT)
    assert len(linux_pins) == 34
    assert "pywin32" not in linux_pins and "packaging" not in linux_pins


def test_generate_sbom_evaluates_platform_python_arch_and_extra_markers():
    macos = generate_sbom.platform_environment("macos", ROOT)
    assert generate_sbom.evaluate_marker("sys_platform == 'darwin' and platform_machine == 'arm64'", macos)
    assert generate_sbom.evaluate_marker("python_version >= '3.12' and python_version < '3.14'", macos)
    assert not generate_sbom.evaluate_marker("sys_platform == 'win32'", macos)
    assert not generate_sbom.evaluate_marker("platform_system == 'Linux'", macos)
    # Optional markers are true only for the extra group being evaluated.
    assert generate_sbom._pins_from_requirements(
        ["only-extra==1.0; extra == 'local-stt'"],
        dict(macos, extra="local-stt"),
        "test-local-stt",
    ) == {"only-extra": "1.0"}
    assert generate_sbom._pins_from_requirements(["only-extra==1.0; extra == 'voice'"], macos, "test-base") == {}


def test_generate_sbom_platform_components_runtime_rust_and_swift(tmp_path):
    docs = {
        platform: json.loads(run_sbom(tmp_path / "d", platform).read_text())
        for platform in ("macos", "linux", "windows")
    }
    pkg_maps = {platform: packages_by_name(doc) for platform, doc in docs.items()}

    runtime_versions = {"macos": "3.13.18", "linux": "3.12.16", "windows": "3.13.17"}
    for platform, version in runtime_versions.items():
        pkgs = pkg_maps[platform]
        assert pkgs["umbadive"]["versionInfo"] == VERSION
        assert pkgs["umbadive"]["licenseConcluded"] == "MIT"
        assert pkgs["umbadive"]["downloadLocation"] == "https://github.com/ivonexauce/UMBA-DIVE"
        assert pkgs["CPython"]["versionInfo"] == version
        assert pkgs["CPython"]["licenseConcluded"] == "PSF-2.0"
        assert pkgs["CPython"]["downloadLocation"].startswith("https://")
    assert (
        pkg_maps["macos"]["CPython"]["downloadLocation"]
        == "https://github.com/astral-sh/python-build-standalone/releases/download/"
        "20261124/cpython-3.13.18%2B20261124-aarch64-apple-darwin-install_only_stripped.tar.gz"
    )
    assert (
        pkg_maps["linux"]["CPython"]["downloadLocation"]
        == "https://github.com/astral-sh/python-build-standalone/releases/download/"
        "20261124/cpython-3.12.16%2B20261124-x86_64-unknown-linux-gnu-install_only.tar.gz"
    )
    assert (
        pkg_maps["windows"]["CPython"]["downloadLocation"]
        == "https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip"
    )

    # First-party Rust workspace crates linked into the shipped Linux/Windows
    # clients (metadata license MIT). Brain-only workspace crates and external
    # crates are outside the shipped artifact scope (external crates are
    # checked by cargo-deny).
    macos_names = set(pkg_maps["macos"])
    linux_names = set(pkg_maps["linux"])
    windows_names = set(pkg_maps["windows"])
    rust_linux = {"umbadive-linux", "umbadive-client-core", "freefall-protocol"}
    rust_windows = {"umbadive-windows", "umbadive-client-core", "freefall-protocol"}
    assert rust_linux <= linux_names
    assert rust_windows <= windows_names
    assert "umbadive-linux" not in windows_names and "umbadive-windows" not in linux_names
    assert not (rust_linux | rust_windows) & macos_names
    for name in rust_linux | rust_windows:
        platform = "linux" if name in rust_linux else "windows"
        pkg = pkg_maps[platform][name]
        assert pkg["versionInfo"] == VERSION
        assert pkg["licenseConcluded"] == "MIT"
        assert pkg["downloadLocation"] == "https://github.com/ivonexauce/UMBA-DIVE"
    for unshipped in ("freefall-gate", "freefall-lines", "freefall-pycompat"):
        assert unshipped not in linux_names | windows_names
    for external in ("serde", "serde_json", "regex", "windows", "x11rb"):
        assert external not in linux_names | windows_names

    # First-party Swift targets compiled into UMBA DIVE.app on macOS; no
    # third-party Swift package dependencies are declared.
    swift = {"FreefallCore", "FreefallClient", "FreefallApp"}
    assert swift <= macos_names
    for name in swift:
        assert pkg_maps["macos"][name]["versionInfo"] == VERSION
        assert pkg_maps["macos"][name]["licenseConcluded"] == "MIT"
        assert pkg_maps["macos"][name]["downloadLocation"] == "https://github.com/ivonexauce/UMBA-DIVE"
        assert name not in linux_names and name not in windows_names
    assert "FixtureApp" not in macos_names  # not staged into the DMG
    assert "umbadive-client" not in macos_names
