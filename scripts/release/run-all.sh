#!/bin/sh
# Run the whole local release pipeline: env, build, test, package, verify.
#
#   scripts/release/run-all.sh
#
# This is intentionally sequential. It stops at the first failure and does not
# upload, force-push, or modify remote refs.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

for step in env build test package verify; do
  printf '\n######## %s ########\n' "$step"
  "$ROOT/scripts/release/$step.sh"
done
printf '\n==> local release pipeline complete\n'
