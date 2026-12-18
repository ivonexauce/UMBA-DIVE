#!/bin/sh
# Build UMBA DIVE.app from this checkout with an ad-hoc signature.
#
#   scripts/release/build.sh
#
# Output: app/build/UMBA DIVE.app (with the UMBA lion icon and model picks).
# This is the app build only; package.sh turns it into the DMG and bundles the
# Python runtime. Use app/scripts/bundle.sh directly for a stable local signing
# identity during development.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

"$ROOT/scripts/release/env.sh"

printf '\n==> building UMBA DIVE.app (release, ad-hoc)\n'
FREEFALL_CONFIG=release FREEFALL_SIGNING=adhoc FREEFALL_LOCAL_SIGN=0 "$ROOT/app/scripts/bundle.sh"

APP="$ROOT/app/build/UMBA DIVE.app"
[ -d "$APP" ] || { echo "error: bundle.sh did not produce $APP" >&2; exit 1; }
[ -x "$APP/Contents/MacOS/UMBADIVE" ] || { echo "error: $APP has no UMBADIVE executable" >&2; exit 1; }
printf '==> built %s\n' "$APP"
