#!/bin/sh
# Build the DMG and place the bundled app beside it in dist/.
#
#   scripts/release/package.sh
#
# Uses scripts/build_dmg.sh (ad-hoc unless FREEFALL_SIGN_ID is set) and then
# copies the signed, brain-bearing app from build/dmg/stage to
# dist/UMBA DIVE.app. It does not notarize and never uploads anything.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

[ -x .venv/bin/python ] || "$ROOT/scripts/release/env.sh"

printf '\n==> packaging UMBA-DIVE.dmg\n'
"$ROOT/scripts/build_dmg.sh"

STAGE="$ROOT/build/dmg/stage/UMBA DIVE.app"
[ -d "$STAGE" ] || { echo "error: build_dmg.sh left no staged app at $STAGE" >&2; exit 1; }
DEST="$ROOT/dist/UMBA DIVE.app"
rm -rf "$DEST"
ditto "$STAGE" "$DEST"
[ -x "$DEST/Contents/MacOS/UMBADIVE" ] || { echo "error: copied app has no UMBADIVE executable" >&2; exit 1; }
[ -d "$DEST/Contents/Resources/brain/python" ] || { echo "error: copied app has no bundled brain" >&2; exit 1; }
codesign --verify --strict --deep "$DEST"

printf '==> packaged %s and %s\n' "$ROOT/dist/UMBA-DIVE.dmg" "$DEST"
