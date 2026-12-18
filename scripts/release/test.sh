#!/bin/sh
# Run the release checks for this checkout.
#
#   scripts/release/test.sh              Python + Swift + Rust
#   ONLY=python scripts/release/test.sh  one group
#   ONLY="python swift" scripts/release/test.sh
#
# Logs: build/release-logs/*.log (override with RELEASE_LOG_DIR).
# The Swift suite uses --no-parallel because the Command Line Tools testing
# framework needs that on this machine.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
LOG_DIR="${RELEASE_LOG_DIR:-$ROOT/build/release-logs}"
mkdir -p "$LOG_DIR"
ONLY="${ONLY:-python swift rust}"

run_logged() {
  name="$1"; shift
  log="$LOG_DIR/$name.log"
  printf '\n==> %s (log: %s)\n' "$name" "$log"
  if "$@" >"$log" 2>&1; then
    tail -n 20 "$log"
  else
    status=$?
    printf 'FAILED: %s (exit %s)\n' "$name" "$status" >&2
    tail -n 120 "$log" >&2
    exit "$status"
  fi
}

case " $ONLY " in
  *" python "*)
    [ -x .venv/bin/python ] || "$ROOT/scripts/release/env.sh"
    # pyproject.toml already passes -q; a second -q (-qq) would hide the
    # final "N passed" summary line that scripts/release/report.py reads.
    run_logged python-tests .venv/bin/python -m pytest -p no:cacheprovider
    ;;
esac

case " $ONLY " in
  *" swift "*)
    run_logged swift-tests "$ROOT/app/scripts/test.sh" --no-parallel
    ;;
esac

case " $ONLY " in
  *" rust "*)
    run_logged rust-fmt cargo fmt --manifest-path "$ROOT/clients/Cargo.toml" --all -- --check
    run_logged rust-tests env FREEFALL_PYTHON="$ROOT/.venv/bin/python" \
      cargo test --locked --manifest-path "$ROOT/clients/Cargo.toml"
    ;;
esac

printf '\n==> release checks passed; logs in %s\n' "$LOG_DIR"
