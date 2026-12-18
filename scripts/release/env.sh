#!/bin/sh
# Prepare and check the local release toolchain for UMBA DIVE.
#
#   scripts/release/env.sh
#
# Creates .venv with the pinned runtime when missing, installs the dev extra,
# and prints the versions recorded in the release report. It does not build,
# sign, notarize, or touch the GitHub repository.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

fail() { printf 'error: %s\n' "$*" >&2; exit 1; }
say() { printf '%s\n' "$*"; }

[ "$(uname -s)" = Darwin ] || fail "UMBA DIVE's macOS release is built on macOS"
[ "$(uname -m)" = arm64 ] || fail "the bundled brain is Apple silicon only; this Mac is $(uname -m)"
MACOS_MAJOR="$(sw_vers -productVersion | cut -d. -f1)"
[ "$MACOS_MAJOR" -ge 14 ] || fail "macOS 14 or newer is required (this Mac has $(sw_vers -productVersion))"

for tool in swift xcode-select python3 curl hdiutil codesign plutil ditto strip shasum git cargo rustc; do
  command -v "$tool" >/dev/null 2>&1 || fail "missing required tool: $tool"
done
SWIFT_MAJOR="$(swift --version 2>/dev/null | sed -n 's/.*Swift version \([0-9]*\)\..*/\1/p' | head -1)"
[ "${SWIFT_MAJOR:-0}" -ge 6 ] || fail "Swift 6 or newer is required (found: $(swift --version 2>&1 | head -1))"

if [ ! -x .venv/bin/python ] || ! .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
  say "==> creating .venv with scripts/install.sh --brain"
  scripts/install.sh --brain
fi
if ! .venv/bin/python -c 'import pytest, umbadive' >/dev/null 2>&1; then
  say "==> installing the dev extra"
  if command -v uv >/dev/null 2>&1; then
    uv pip install --quiet --python .venv/bin/python -e '.[dev]'
  else
    .venv/bin/python -m pip install --quiet --disable-pip-version-check -e '.[dev]'
  fi
fi
.venv/bin/python -c 'import pytest, umbadive; print("brain", umbadive.__version__)' >/dev/null   || fail "the Python brain or pytest is not importable from .venv"

say "==> UMBA DIVE release environment"
say "    macOS:   $(sw_vers -productVersion) ($(uname -m))"
say "    Swift:   $(swift --version 2>&1 | head -1)"
say "    Python:  $(.venv/bin/python --version 2>&1) at .venv"
say "    Cargo:   $(cargo --version 2>&1)"
say "    Rust:    $(rustc --version 2>&1)"
say "    xcode:   $(xcode-select -p 2>&1)"
say "    repo:    $ROOT"
say "    HEAD:    $(git rev-parse --short HEAD 2>/dev/null || echo 'unknown') ($(git branch --show-current 2>/dev/null || echo 'detached'))"
say "==> environment ready"
