#!/usr/bin/env python3
"""Deterministic SPDX 2.3 SBOM generator for UMBA DIVE release artifacts.

Stdlib only; no network and no GitHub API. Reads the checked-in build metadata
(pyproject.toml, hash locks, CPython pins, Cargo workspace manifests and the
Swift package manifest) and emits one SPDX JSON document scoped to the platform
artifact that is released:

    python3 scripts/ci/generate_sbom.py <macos|linux|windows> <out.spdx.json> --version VERSION

`--version` is mandatory: it is the release version, and the SPDX document
namespace is derived from it (`.../sbom/<platform>/v<version>`). The same
inputs and version always produce the same bytes (fixed creation timestamp,
deterministic ordering, no build-machine paths).

Platform scope:
  macos    UMBA-DIVE.dmg: bundled CPython runtime, first-party `umbadive`
           Python package, pinned runtime Python distributions (base + local-stt
           extra), and the first-party Swift app targets compiled into
           UMBA DIVE.app. No third-party Swift packages are declared.
  linux    UMBA-DIVE-linux-x86_64.AppImage: bundled CPython runtime, first-party
           `umbadive` Python package, pinned base Python distributions and the
           first-party Rust workspace crates linked into `umbadive-linux`.
  windows  UMBA-DIVE-windows-x64.msi: bundled python.org embeddable CPython,
           first-party `umbadive` Python package, pinned base Python
           distributions (including pywin32) and the first-party Rust workspace
           crates linked into `umbadive-windows`.

Third-party Rust crates are pinned in clients/Cargo.lock and their license
policy is checked by cargo-deny (clients/deny.toml); they are intentionally
outside this first-party Rust scope rather than assigned guessed licenses.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SPDX_VERSION = "SPDX-2.3"
SPDX_IDENTIFIER = "SPDXRef-DOCUMENT"
DATA_LICENSE = "CC0-1.0"
# Fixed timestamp so repeated runs on any machine produce identical bytes.
CREATED = "1970-01-01T00:00:00Z"
CREATOR = "Tool: umbadive-sbom-generator-1.0.0"
NOASSERTION = "NOASSERTION"
REPO_URL = "https://github.com/ivonexauce/UMBA-DIVE"

PLATFORMS = ("macos", "linux", "windows")
SBOM_FILENAMES = {platform: f"umbadive-sbom-{platform}.spdx.json" for platform in PLATFORMS}

# Verified PyPI license metadata (checked 2026-12-21 from PyPI JSON for each
# exact pinned version). Expressions use SPDX identifiers; anything absent is
# emitted as NOASSERTION, never guessed.
# Provenance of the mappings:
# - SPDX License-Expression / exact SPDX license field: cryptography, cffi,
#   certifi, numpy, pillow, packaging, pygments, typing-extensions, ..., and the
#   many MIT/BSD/Apache expressions below.
# - PyPI free text mapped to SPDX after checking the project license: "Apache
#   2.0" -> Apache-2.0 (flatbuffers); "PSF" plus the Python Software Foundation
#   classifier -> PSF-2.0 (pywin32); "BSD" plus the BSD classifier ->
#   BSD-3-Clause after checking upstream LICENSE files (mpmath, sympy).
PYTHON_LICENSES: dict[str, str] = {
    # Base runtime dependencies
    "annotated-types": "MIT",
    "anyio": "MIT",
    "attrs": "MIT",
    "certifi": "MPL-2.0",
    "cffi": "MIT-0",
    "click": "BSD-3-Clause",
    "cryptography": "Apache-2.0 OR BSD-3-Clause",
    "h11": "MIT",
    "httpcore": "BSD-3-Clause",
    "httpx": "BSD-3-Clause",
    "httpx-sse": "MIT",
    "idna": "BSD-3-Clause",
    "jsonschema": "MIT",
    "jsonschema-specifications": "MIT",
    "mcp": "MIT",
    "msgpack": "Apache-2.0",
    "mss": "MIT",
    "pillow": "MIT-CMU",
    "pycparser": "BSD-3-Clause",
    "pydantic": "MIT",
    "pydantic-core": "MIT",
    "pydantic-settings": "MIT",
    "pyjwt": "MIT",
    "pyobjc-core": "MIT",
    "pyobjc-framework-applicationservices": "MIT",
    "pyobjc-framework-avfoundation": "MIT",
    "pyobjc-framework-cocoa": "MIT",
    "pyobjc-framework-coreaudio": "MIT",
    "pyobjc-framework-coremedia": "MIT",
    "pyobjc-framework-coretext": "MIT",
    "pyobjc-framework-quartz": "MIT",
    "pyobjc-framework-screencapturekit": "MIT",
    "python-dotenv": "BSD-3-Clause",
    "python-multipart": "Apache-2.0",
    "python-socks": "Apache-2.0",
    "pywin32": "PSF-2.0",
    "referencing": "MIT",
    "rpds-py": "MIT",
    "sse-starlette": "BSD-3-Clause",
    "starlette": "BSD-3-Clause",
    "typing-extensions": "PSF-2.0",
    "typing-inspection": "MIT",
    "uvicorn": "BSD-3-Clause",
    "websockets": "BSD-3-Clause",
    # local-stt extra (macOS DMG) and optional voice dep
    "coloredlogs": "MIT",
    "flatbuffers": "Apache-2.0",
    "humanfriendly": "MIT",
    "mpmath": "BSD-3-Clause",
    "numpy": "BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0",
    "onnx-asr": "MIT",
    "onnxruntime": "MIT",
    "packaging": "Apache-2.0 OR BSD-2-Clause",
    "protobuf": "BSD-3-Clause",
    "sounddevice": "MIT",
    "sympy": "BSD-3-Clause",
    # Known optional/dev/test packages (not included in release SBOMs)
    "coverage": "Apache-2.0",
    "iniconfig": "MIT",
    "pluggy": "MIT",
    "pygments": "BSD-2-Clause",
    "pytest": "MIT",
    "setuptools": "MIT",
}

# Per-platform shipped artifact facts. `extras` are the runtime optional
# dependency groups that ship in the artifact; "dev" is never a runtime extra.
PLATFORM_SPECS: dict[str, dict] = {
    "macos": {
        "artifact": "UMBA-DIVE.dmg",
        "sys_platform": "darwin",
        "platform_system": "Darwin",
        "platform_machine": "arm64",
        "os_name": "posix",
        "extras": ("local-stt",),
        "lock": "scripts/brain-lock.txt",
        "rust_crate": None,
        "swift_product": "FreefallApp",
    },
    "linux": {
        "artifact": "UMBA-DIVE-linux-x86_64.AppImage",
        "sys_platform": "linux",
        "platform_system": "Linux",
        "platform_machine": "x86_64",
        "os_name": "posix",
        "extras": (),
        "lock": None,
        "rust_crate": "umbadive-linux",
        "swift_product": None,
    },
    "windows": {
        "artifact": "UMBA-DIVE-windows-x64.msi",
        "sys_platform": "win32",
        "platform_system": "Windows",
        "platform_machine": "AMD64",
        "os_name": "nt",
        "extras": (),
        "lock": "scripts/brain-lock-windows.txt",
        "rust_crate": "umbadive-windows",
        "swift_product": None,
    },
}


def normalize_name(name: str) -> str:
    """PEP 503 canonical distribution name."""
    return re.sub(r"[-_.]+", "-", name).lower()


def license_for(name: str) -> str:
    """Verified SPDX license expression, or NOASSERTION when unknown."""
    return PYTHON_LICENSES.get(normalize_name(name), NOASSERTION)


# ---------------------------------------------------------------- dependency parsing
_PIN_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9._+!-]*)(?:\s*;\s*(.+))?$")
_MARKER_TOKEN_RE = re.compile(
    r"\s*(?:"
    r"(?P<lparen>\()|(?P<rparen>\))|"
    r"(?P<op>===|==|!=|<=|>=|~=|<|>)|"
    r"(?P<bool>and\b|or\b)|"
    r"(?P<in_op>not\s+in\b|in\b)|"
    r"(?P<string>'[^']*'|\"[^\"]*\")|"
    r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r")"
)
_VERSION_VARS = {"python_version", "python_full_version"}


def parse_requirement(requirement: str) -> tuple[str, str, str | None]:
    """Parse an exact-pin requirement into (normalized name, version, marker)."""
    match = _PIN_RE.fullmatch(requirement.strip())
    if not match:
        raise ValueError(f"dependency is not an exact == pin: {requirement!r}")
    name, version, marker = match.groups()
    return normalize_name(name), version, marker.strip() if marker else None


def project_dependency_groups(root: Path = ROOT) -> dict[str, list[str]]:
    """Read every pin from pyproject.toml using tomllib (no line-based regex).

    Returns raw requirement strings grouped as `project` (runtime base),
    `optional:<extra>` for every optional-dependency group (including `dev`),
    and `build-system`. tomllib parses complete arrays, including multiple pins
    on one physical line (iniconfig, pluggy, pygments in the dev group).
    """
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    groups: dict[str, list[str]] = {"project": list(project.get("dependencies", []))}
    for extra, deps in project.get("optional-dependencies", {}).items():
        groups[f"optional:{extra}"] = list(deps)
    groups["build-system"] = list(data.get("build-system", {}).get("requires", []))
    return groups


def _tokenize_marker(marker: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    while pos < len(marker):
        match = _MARKER_TOKEN_RE.match(marker, pos)
        if not match or match.end() == pos:
            raise ValueError(f"unsupported marker syntax: {marker!r} at {pos}")
        kind = match.lastgroup
        assert kind is not None
        value = match.group(kind)
        if kind == "string":
            value = value[1:-1]
        elif kind == "in_op":
            kind = "in_op"
            value = "not in" if value.startswith("not") else "in"
        elif kind == "bool":
            value = value
        tokens.append((kind, value))
        pos = match.end()
        while pos < len(marker) and marker[pos].isspace():
            pos += 1
    return tokens


def _version_tuple(value: str) -> tuple[int, ...]:
    match = re.fullmatch(r"\d+(?:\.\d+)*", value)
    if not match:
        raise ValueError(f"not a numeric version in marker: {value!r}")
    return tuple(int(part) for part in value.split("."))


def _compare_marker(lhs: str, op: str, rhs: str, variable: str) -> bool:
    if op in ("in", "not in"):
        found = lhs in rhs
        return not found if op == "not in" else found
    if variable in _VERSION_VARS:
        left = _version_tuple(lhs)
        right = _version_tuple(rhs)
        width = max(len(left), len(right))
        left += (0,) * (width - len(left))
        right += (0,) * (width - len(right))
        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if op == "<":
            return left < right
        if op == "<=":
            return left <= right
        if op == ">":
            return left > right
        if op == ">=":
            return left >= right
        if op == "~=":
            if len(right) < 2:
                raise ValueError(f"invalid ~= version: {rhs!r}")
            prefix = right[:-1]
            return left >= right and left[: len(prefix)] == prefix
        if op == "===":
            return lhs == rhs
        raise ValueError(f"unsupported version marker operator: {op!r}")
    if op == "==":
        return lhs == rhs
    if op == "!=":
        return lhs != rhs
    if op == "<":
        return lhs < rhs
    if op == "<=":
        return lhs <= rhs
    if op == ">":
        return lhs > rhs
    if op == ">=":
        return lhs >= rhs
    if op == "===":
        return lhs == rhs
    raise ValueError(f"unsupported marker operator {op!r} for {variable!r}")


class _MarkerParser:
    def __init__(self, tokens: list[tuple[str, str]], env: dict[str, str]):
        self.tokens = tokens
        self.env = env
        self.pos = 0

    def parse(self) -> bool:
        if not self.tokens:
            raise ValueError("empty marker")
        result = self._or()
        if self.pos != len(self.tokens):
            raise ValueError(f"unexpected marker token {self.tokens[self.pos]!r}")
        return result

    def _peek(self) -> tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _or(self) -> bool:
        value = self._and()
        while self._peek() == ("bool", "or"):
            self.pos += 1
            right = self._and()
            value = value or right
        return value

    def _and(self) -> bool:
        value = self._atom()
        while self._peek() == ("bool", "and"):
            self.pos += 1
            right = self._atom()
            value = value and right
        return value

    def _atom(self) -> bool:
        token = self._peek()
        if token is None:
            raise ValueError("unexpected end of marker")
        if token[0] == "lparen":
            self.pos += 1
            value = self._or()
            closing = self._peek()
            if closing != ("rparen", ")"):
                raise ValueError("unclosed parenthesis in marker")
            self.pos += 1
            return value
        if token[0] != "name":
            raise ValueError(f"expected marker variable, got {token!r}")
        variable = token[1]
        self.pos += 1
        if variable not in self.env:
            raise ValueError(f"unsupported marker variable {variable!r}")
        op_token = self._peek()
        if op_token is None or op_token[0] not in ("op", "in_op"):
            raise ValueError(f"expected marker operator after {variable!r}")
        self.pos += 1
        rhs_token = self._peek()
        if rhs_token is None or rhs_token[0] != "string":
            raise ValueError(f"expected quoted marker value after {op_token[1]!r}")
        self.pos += 1
        return _compare_marker(self.env[variable], op_token[1], rhs_token[1], variable)


def evaluate_marker(marker: str, env: dict[str, str]) -> bool:
    """Evaluate the PEP 508 marker subset used by project dependencies."""
    return _MarkerParser(_tokenize_marker(marker), env).parse()


def platform_environment(platform: str, root: Path = ROOT) -> dict[str, str]:
    """Marker environment for the platform's bundled CPython runtime."""
    if platform not in PLATFORM_SPECS:
        raise ValueError(f"unknown platform {platform!r}; use one of {sorted(PLATFORM_SPECS)}")
    spec = PLATFORM_SPECS[platform]
    runtime = runtime_info(platform, root)
    python_version = ".".join(runtime["version"].split(".")[:2])
    return {
        "sys_platform": spec["sys_platform"],
        "platform_system": spec["platform_system"],
        "platform_machine": spec["platform_machine"],
        "os_name": spec["os_name"],
        "implementation_name": "cpython",
        "platform_python_implementation": "CPython",
        "python_version": python_version,
        "python_full_version": runtime["version"],
        "extra": "",
    }


def parse_lock_pins(path: Path) -> dict[str, str]:
    """Parse a pip --require-hashes lock completely (every pin and hash line)."""
    text = path.read_text(encoding="utf-8")
    pins: dict[str, str] = {}
    hashes: dict[str, list[str]] = {}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith("\\"):
            line = line[:-1].strip()
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9][A-Za-z0-9._+!-]*)", line)
        if match:
            name = normalize_name(match.group(1))
            if name in pins:
                raise ValueError(f"duplicate pin in {path}: {name}")
            pins[name] = match.group(2)
            hashes[name] = []
            current = name
            continue
        hash_match = re.fullmatch(r"--hash=sha256:([0-9a-f]{64})", line)
        if hash_match:
            if current is None:
                raise ValueError(f"hash line before any pin in {path}: {raw!r}")
            hashes[current].append(hash_match.group(1))
            continue
        raise ValueError(f"unexpected line in {path}: {raw!r}")
    for name, package_hashes in hashes.items():
        if not package_hashes:
            raise ValueError(f"pin {name} in {path} has no sha256 hash")
    return pins


def _pins_from_requirements(requirements: list[str], env: dict[str, str], group: str) -> dict[str, str]:
    pins: dict[str, str] = {}
    for requirement in requirements:
        name, version, marker = parse_requirement(requirement)
        if marker is not None and not evaluate_marker(marker, env):
            continue
        if name in pins and pins[name] != version:
            raise ValueError(f"conflicting pins for {name} in {group}: {pins[name]} vs {version}")
        pins[name] = version
    return pins


def runtime_python_pins(platform: str, root: Path = ROOT) -> dict[str, str]:
    """Exact runtime Python pins shipped on `platform` (lock validated if present).

    Base project dependencies plus the platform's shipped extras, filtered by
    markers for that platform's CPython runtime. `dev` is never included. For
    macOS/Windows the checked-in hash lock is parsed completely and must match
    the pins plus build backend; build-only tools pruned from the final artifact
    (setuptools) are not returned.
    """
    if platform not in PLATFORM_SPECS:
        raise ValueError(f"unknown platform {platform!r}; use one of {sorted(PLATFORM_SPECS)}")
    spec = PLATFORM_SPECS[platform]
    env = platform_environment(platform, root)
    groups = project_dependency_groups(root)
    if "project" not in groups:
        raise ValueError("pyproject.toml has no [project] dependencies")
    pins = _pins_from_requirements(groups["project"], env, "[project.dependencies]")
    for extra in spec["extras"]:
        if extra == "dev":
            raise ValueError("the dev dependency group must never be part of a release artifact")
        group = f"optional:{extra}"
        if group not in groups:
            raise ValueError(f"platform {platform!r} needs missing extra {extra!r}")
        # PEP 508 evaluates `extra == "..."` markers inside an optional group.
        extra_env = dict(env, extra=extra)
        for name, version in _pins_from_requirements(
            groups[group], extra_env, f"[project.optional-dependencies.{extra}]"
        ).items():
            if name in pins and pins[name] != version:
                raise ValueError(f"conflicting pins for {name} between base and extra {extra!r}")
            pins[name] = version
    if spec["lock"]:
        lock_path = root / spec["lock"]
        lock_pins = parse_lock_pins(lock_path)
        build_pins = _pins_from_requirements(groups.get("build-system", []), env, "[build-system.requires]")
        expected = dict(pins)
        for name, version in build_pins.items():
            if name in expected and expected[name] != version:
                raise ValueError(f"conflicting pins for {name} between runtime and build-system")
            expected[name] = version
        missing = sorted(set(expected) - set(lock_pins))
        extra = sorted(set(lock_pins) - set(expected))
        wrong = sorted(
            f"{name}: lock {lock_pins[name]}, expected {expected[name]}"
            for name in set(expected) & set(lock_pins)
            if lock_pins[name] != expected[name]
        )
        if missing or extra or wrong:
            details = []
            if missing:
                details.append("missing " + ", ".join(missing))
            if extra:
                details.append("unexpected " + ", ".join(extra))
            details.extend(wrong)
            raise ValueError(f"{spec['lock']} does not match pyproject.toml pins: {'; '.join(details)}")
    return pins


# ---------------------------------------------------------------- runtime pins
def runtime_info(platform: str, root: Path = ROOT) -> dict[str, str]:
    """Bundled CPython runtime version, source URL and description for a platform."""
    if platform == "macos":
        path = root / "scripts" / "dmg_brain.py"
        text = path.read_text(encoding="utf-8")
        block = re.search(r"RUNTIME\s*=\s*\{(.*?)\}", text, re.S)
        if not block:
            raise ValueError(f"cannot find RUNTIME pin in {path}")
        version_match = re.search(r'"python"\s*:\s*"(\d+\.\d+\.\d+)"', block.group(1))
        release_match = re.search(r'"release"\s*:\s*"([^"]+)"', block.group(1))
        asset_match = re.search(r'"asset"\s*:\s*"([^"]+)"', block.group(1))
        if not (version_match and release_match and asset_match):
            raise ValueError(f"cannot parse RUNTIME pin in {path}")
        version = version_match.group(1)
        asset = asset_match.group(1)
        url = (
            "https://github.com/astral-sh/python-build-standalone/releases/download/"
            f"{release_match.group(1)}/{asset.replace('+', '%2B')}"
        )
        return {
            "version": version,
            "url": url,
            "comment": f"Bundled CPython runtime from python-build-standalone ({asset})",
        }
    if platform == "linux":
        path = root / "clients" / "linux" / "packaging" / "build-appimage.sh"
        text = path.read_text(encoding="utf-8")
        match = re.search(r'(?m)^PYTHON="([^"]+)"', text)
        if not match:
            raise ValueError(f"cannot find PYTHON pin in {path}")
        fields = match.group(1).split("|")
        if len(fields) != 3:
            raise ValueError(f"unexpected PYTHON pin format in {path}: {match.group(1)!r}")
        name, url, _ = fields
        version_match = re.search(r"cpython-(\d+\.\d+\.\d+)\+", name)
        if not version_match:
            raise ValueError(f"cannot parse CPython version from {name!r} in {path}")
        return {
            "version": version_match.group(1),
            "url": url,
            "comment": f"Bundled CPython runtime from python-build-standalone ({name})",
        }
    if platform == "windows":
        path = root / "clients" / "windows" / "packaging" / "build-msi.ps1"
        text = path.read_text(encoding="utf-8")
        match = re.search(r'\$PythonVersion\s*=\s*"(\d+\.\d+\.\d+)"', text)
        if not match:
            raise ValueError(f"cannot find PythonVersion pin in {path}")
        version = match.group(1)
        return {
            "version": version,
            "url": f"https://www.python.org/ftp/python/{version}/python-{version}-embed-amd64.zip",
            "comment": f"Bundled python.org embeddable CPython runtime (amd64, {version})",
        }
    raise ValueError(f"unknown platform {platform!r}; use one of {sorted(PLATFORM_SPECS)}")


# ---------------------------------------------------------------- first-party manifests
def _project_info(root: Path) -> tuple[dict, str, str]:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    version = str(project["version"])
    license_value = project.get("license")
    if isinstance(license_value, dict):
        license_text = license_value.get("text")
    else:
        license_text = license_value
    if not isinstance(license_text, str) or not license_text.strip():
        raise ValueError("pyproject.toml [project].license has no license text")
    return data, version, license_text.strip()


def _rust_closure(root: Path, root_crate: str) -> list[dict[str, str]]:
    """First-party Rust workspace crates linked into `root_crate`."""
    clients = root / "clients"
    workspace_data = tomllib.loads((clients / "Cargo.toml").read_text(encoding="utf-8"))
    workspace = workspace_data["workspace"]
    workspace_package = workspace.get("package", {})
    workspace_deps = workspace.get("dependencies", {})
    members = workspace.get("members", [])
    manifests: dict[str, dict] = {}
    by_path: dict[Path, str] = {}
    for member in members:
        manifest_path = (clients / member / "Cargo.toml").resolve()
        data = tomllib.loads(manifest_path.read_text(encoding="utf-8"))
        package = data.get("package", {})
        name = package.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"{manifest_path} has no [package].name")
        if name in manifests:
            raise ValueError(f"duplicate Rust workspace package {name!r}")
        manifests[name] = {"path": manifest_path, "data": data, "member": member}
        by_path[manifest_path] = name

    def resolve_workspace_field(package: dict, key: str):
        value = package.get(key)
        if isinstance(value, dict) and value.get("workspace") is True:
            if key not in workspace_package:
                raise ValueError(f"workspace.package has no {key!r} for a member crate")
            return workspace_package[key]
        return value

    def dependency_target(member: str, dep_key: str, dep_spec) -> str | None:
        if not isinstance(dep_spec, dict):
            return None
        if "path" in dep_spec:
            manifest = (manifests[member]["path"].parent / dep_spec["path"] / "Cargo.toml").resolve()
            target = by_path.get(manifest)
            if target is None:
                raise ValueError(f"Rust path dependency {dep_key!r} from {member} does not name a workspace member")
            return target
        if dep_spec.get("workspace") is True:
            ws_spec = workspace_deps.get(dep_key)
            if isinstance(ws_spec, dict) and "path" in ws_spec:
                manifest = (clients / ws_spec["path"] / "Cargo.toml").resolve()
                target = by_path.get(manifest)
                if target is None:
                    raise ValueError(f"Rust workspace dependency {dep_key!r} does not name a workspace member")
                return target
        return None

    edges: dict[str, list[str]] = {}
    for name, entry in manifests.items():
        data = entry["data"]
        targets: list[str] = []
        tables = [data.get("dependencies", {})]
        for target_cfg in data.get("target", {}).values():
            if isinstance(target_cfg, dict):
                tables.append(target_cfg.get("dependencies", {}))
        for table in tables:
            if not isinstance(table, dict):
                continue
            for dep_key, dep_spec in table.items():
                target = dependency_target(name, dep_key, dep_spec)
                if target is not None and target not in targets:
                    targets.append(target)
        edges[name] = targets

    if root_crate not in manifests:
        raise ValueError(f"Rust root crate {root_crate!r} is not a workspace member")
    seen: set[str] = set()
    stack = [root_crate]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        seen.add(name)
        stack.extend(edges[name])

    result: list[dict[str, str]] = []
    for name in sorted(seen):
        entry = manifests[name]
        package = entry["data"]["package"]
        version = resolve_workspace_field(package, "version")
        license_text = resolve_workspace_field(package, "license")
        if not isinstance(version, str) or not version:
            raise ValueError(f"Rust crate {name} has no version")
        if not isinstance(license_text, str) or not license_text:
            raise ValueError(f"Rust crate {name} has no license declaration")
        result.append(
            {
                "name": name,
                "version": version,
                "license": license_text,
                "comment": (f"First-party Rust workspace crate linked into {root_crate} (clients/{entry['member']})"),
            }
        )
    return result


def _swift_closure(root: Path, product: str) -> list[str]:
    """First-party Swift target names compiled into the app product."""
    path = root / "app" / "Package.swift"
    text = path.read_text(encoding="utf-8")
    if re.search(r"\.package\s*\(", text):
        raise ValueError("app/Package.swift declares a third-party Swift package; scope must be updated")
    targets: dict[str, list[str]] = {}
    for match in re.finditer(r"\.(target|executableTarget|testTarget)\s*\(", text):
        kind = match.group(1)
        open_idx = text.find("(", match.start())
        depth = 0
        i = open_idx
        quote: str | None = None
        escaped = False
        while i < len(text):
            ch = text[i]
            if quote is not None:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == quote:
                    quote = None
            elif ch in ("'", '"'):
                quote = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        if depth != 0:
            raise ValueError(f"unterminated Swift target declaration in {path}")
        block = text[open_idx : i + 1]
        name_match = re.search(r'\bname\s*:\s*"([^"]+)"', block)
        if not name_match:
            raise ValueError(f"Swift target declaration without name in {path}")
        name = name_match.group(1)
        if kind == "testTarget":
            continue
        deps_match = re.search(r"\bdependencies\s*:\s*\[([^\]]*)\]", block, re.S)
        deps = re.findall(r'"([^"]+)"', deps_match.group(1)) if deps_match else []
        if name in targets:
            raise ValueError(f"duplicate Swift target {name!r} in {path}")
        targets[name] = deps
    if product not in targets:
        raise ValueError(f"Swift product target {product!r} not found in {path}")
    seen: set[str] = set()
    stack = [product]
    while stack:
        name = stack.pop()
        if name in seen:
            continue
        if name not in targets:
            raise ValueError(f"Swift dependency {name!r} is not a local target in {path}")
        seen.add(name)
        stack.extend(targets[name])
    return sorted(seen)


# ---------------------------------------------------------------- document build
def _scope_comment(platform: str, version: str, spec: dict, runtime: dict) -> str:
    parts = [
        f"SPDX 2.3 SBOM for UMBA DIVE {version} {spec['artifact']} "
        f"({platform}; CPython {runtime['version']} on {spec['platform_machine']}).",
        "Included: bundled CPython runtime, first-party Python package 'umbadive', and exact pinned "
        "Python runtime distributions applicable to this platform.",
    ]
    if spec["extras"]:
        parts.append("Enabled runtime extras: " + ", ".join(spec["extras"]) + ".")
    else:
        parts.append("No optional runtime extras are enabled.")
    parts.append(
        "Excluded: dev/test dependencies, the 'voice' extra where not shipped, build-only tools "
        "pruned from the shipped runtime (setuptools, pip), and dependencies excluded by "
        "platform/Python/architecture markers."
    )
    if platform == "macos":
        parts.append(
            "Swift: first-party app targets FreefallCore, FreefallClient and FreefallApp compiled "
            "into UMBA DIVE.app from app/Package.swift; no third-party Swift packages are declared "
            "(only macOS system frameworks are linked)."
        )
    else:
        parts.append(
            "Rust: first-party workspace crates linked into the shipped client binary. Third-party "
            "Rust crates pinned in clients/Cargo.lock are checked against the license allowlist by "
            "cargo-deny (clients/deny.toml) and are outside this first-party SBOM scope."
        )
    parts.append(
        "Licenses: verified PyPI metadata for Python distributions, first-party project license for "
        "UMBA DIVE components, PSF-2.0 for CPython; unknown licenses are NOASSERTION. "
        "copyrightText is NOASSERTION. Creation timestamp is fixed for reproducible output."
    )
    return " ".join(parts)


def build_document(platform: str, version: str, root: Path = ROOT) -> dict:
    """Build the SPDX 2.3 document for one platform and explicit release version."""
    if platform not in PLATFORM_SPECS:
        raise ValueError(f"unknown platform {platform!r}; use one of {sorted(PLATFORM_SPECS)}")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._+-]*", version):
        raise ValueError(f"invalid release version {version!r}; pass an explicit version like 0.3.0")
    spec = PLATFORM_SPECS[platform]
    runtime = runtime_info(platform, root)
    _, project_version, project_license = _project_info(root)
    entries: list[dict[str, str]] = []

    def add(name: str, ver: str, license_text: str, download: str, comment: str = "") -> None:
        entries.append(
            {
                "name": name,
                "versionInfo": ver,
                "license": license_text,
                "downloadLocation": download,
                "comment": comment,
            }
        )

    add(
        "umbadive",
        project_version,
        project_license,
        REPO_URL,
        f"First-party Python package (brain) installed in {spec['artifact']}",
    )
    add("CPython", runtime["version"], "PSF-2.0", runtime["url"], runtime["comment"])
    for name, pin_version in sorted(runtime_python_pins(platform, root).items()):
        add(
            name,
            pin_version,
            license_for(name),
            f"https://pypi.org/project/{name}/{pin_version}/",
            "Python runtime distribution pinned in pyproject.toml",
        )
    if spec["rust_crate"]:
        for crate in _rust_closure(root, spec["rust_crate"]):
            add(
                crate["name"],
                crate["version"],
                crate["license"],
                REPO_URL,
                crate["comment"],
            )
    if spec["swift_product"]:
        for target in _swift_closure(root, spec["swift_product"]):
            add(
                target,
                version,
                project_license,
                REPO_URL,
                "First-party Swift target compiled into UMBADIVE in UMBA DIVE.app",
            )

    entries.sort(key=lambda item: (item["name"].casefold(), item["name"], item["versionInfo"], item["comment"]))
    packages = []
    for index, entry in enumerate(entries, 1):
        package = {
            "SPDXID": f"SPDXRef-Package-{index}",
            "name": entry["name"],
            "versionInfo": entry["versionInfo"],
            "downloadLocation": entry["downloadLocation"],
            "filesAnalyzed": False,
            "licenseConcluded": entry["license"],
            "licenseDeclared": entry["license"],
            "copyrightText": NOASSERTION,
        }
        if entry["comment"]:
            package["comment"] = entry["comment"]
        packages.append(package)
    relationships = [
        {
            "spdxElementId": SPDX_IDENTIFIER,
            "relationship": "DESCRIBES",
            "relatedSpdxElement": package["SPDXID"],
        }
        for package in packages
    ]
    return {
        "spdxVersion": SPDX_VERSION,
        "dataLicense": DATA_LICENSE,
        "SPDXID": SPDX_IDENTIFIER,
        "name": f"umbadive-{platform}-sbom",
        "documentNamespace": f"https://github.com/ivonexauce/UMBA-DIVE/sbom/{platform}/v{version}",
        "creationInfo": {"created": CREATED, "creators": [CREATOR]},
        "comment": _scope_comment(platform, version, spec, runtime),
        "packages": packages,
        "relationships": relationships,
    }


# ---------------------------------------------------------------- CLI
USAGE = "usage: generate_sbom.py <macos|linux|windows> <out.spdx.json> --version VERSION"


def _parse_args(argv: list[str]) -> tuple[str, Path, str]:
    args = list(argv[1:])
    positionals: list[str] = []
    version: str | None = None
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--version":
            if i + 1 >= len(args):
                raise ValueError("--version requires a value")
            if version is not None:
                raise ValueError("--version may only be given once")
            version = args[i + 1]
            i += 2
            continue
        if arg.startswith("--version="):
            if version is not None:
                raise ValueError("--version may only be given once")
            version = arg.split("=", 1)[1]
            i += 1
            continue
        if arg.startswith("-"):
            raise ValueError(f"unknown option {arg!r}")
        positionals.append(arg)
        i += 1
    if not positionals:
        raise ValueError("platform is required")
    if len(positionals) > 2:
        raise ValueError("too many positional arguments")
    platform = positionals[0]
    if platform not in PLATFORM_SPECS:
        raise ValueError(f"unknown platform {platform!r}; use one of {sorted(PLATFORM_SPECS)}")
    if not version:
        raise ValueError("--version VERSION is required (explicit release version, e.g. --version 0.3.0)")
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._+-]*", version):
        raise ValueError(f"invalid release version {version!r}")
    out = Path(positionals[1]) if len(positionals) == 2 else ROOT / "dist" / SBOM_FILENAMES[platform]
    return platform, out, version


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print(USAGE)
        return 0
    try:
        platform, out, version = _parse_args(argv)
        doc = build_document(platform, version)
    except (ValueError, OSError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((json.dumps(doc, indent=2) + "\n").encode("utf-8"))
    print(f"SBOM ({platform}): {len(doc['packages'])} packages -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
