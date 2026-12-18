#!/bin/sh
# Verify the local release, then write dist/checksums.txt and the reports.
#
#   scripts/release/verify.sh
#
# Runs scripts/check_dmg.sh against the DMG (mount, clean PATH, app self-test),
# checks the copied app's signature and Info.plist, and calls
# scripts/release/report.py with the logs from scripts/release/test.sh.
set -eu
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
LOG_DIR="${RELEASE_LOG_DIR:-$ROOT/build/release-logs}"
mkdir -p "$LOG_DIR"
DIST="$ROOT/dist"
DMG="$DIST/UMBA-DIVE.dmg"
APP="$DIST/UMBA DIVE.app"

[ -f "$DMG" ] || { echo "error: no $DMG (run scripts/release/package.sh)" >&2; exit 1; }
[ -d "$APP" ] || { echo "error: no $APP (run scripts/release/package.sh)" >&2; exit 1; }

printf '\n==> verifying the DMG (mount + app self-test)\n'
"$ROOT/scripts/check_dmg.sh" "$DMG" >"$LOG_DIR/dmg-check.log" 2>&1 || {
  status=$?
  cat "$LOG_DIR/dmg-check.log" >&2
  exit "$status"
}
tail -n 20 "$LOG_DIR/dmg-check.log"

printf '\n==> checking the app copy\n'
codesign --verify --strict --deep "$APP"
[ -x "$APP/Contents/MacOS/UMBADIVE" ] || { echo "error: app executable missing" >&2; exit 1; }
plutil -lint "$APP/Contents/Info.plist" >/dev/null
BUNDLE_ID="$(plutil -extract CFBundleIdentifier raw -o - "$APP/Contents/Info.plist")"
[ "$BUNDLE_ID" = "ai.umba.dive" ] || { echo "error: unexpected bundle id $BUNDLE_ID" >&2; exit 1; }
VERSION="$(plutil -extract CFBundleShortVersionString raw -o - "$APP/Contents/Info.plist")"
[ "$VERSION" = "0.3.0" ] || { echo "error: unexpected version $VERSION" >&2; exit 1; }
printf '   bundle id: %s; version: %s\n' "$BUNDLE_ID" "$VERSION"

printf '\n==> copying install and limitations docs into dist\n'
for doc in INSTALL.md LIMITATIONS.md RELEASE.md; do
  cp "$ROOT/$doc" "$DIST/$doc"
done

printf '\n==> writing checksums and reports\n'
.venv/bin/python "$ROOT/scripts/release/report.py" --root "$ROOT" --dist "$DIST" --logs "$LOG_DIR"

printf '\n==> checking dist/checksums.txt\n'
( cd "$DIST" && shasum -a 256 -c checksums.txt >/dev/null ) || {
  echo "error: dist/checksums.txt does not verify" >&2
  exit 1
}
printf '   all checksums OK\n'

printf '==> verified %s\n' "$DMG"
