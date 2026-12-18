#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
cd "$(dirname "$0")/.."

bundled=false
if [[ ${1:-} == --bundled ]]; then bundled=true; shift; fi
if [[ $# != 0 ]]; then echo 'Usage: test_installer.sh [--bundled]' >&2; exit 2; fi
app='/Applications/AI Video Dubber.app'
receipt='hu.robczart.aivideodubber.preview'
pkg='dist/AI-Video-Dubber-Preview-arm64.pkg'
test -f "$pkg"
if [[ -e "$app" || -L "$app" ]] || pkgutil --pkg-info "$receipt" >/dev/null 2>&1; then
  echo 'An existing preview installation was found. Use a clean test machine.' >&2
  exit 1
fi
cleanup() {
  sudo rm -rf "$app"
  sudo pkgutil --forget "$receipt" >/dev/null 2>&1 || true
}
trap cleanup EXIT
sudo installer -pkg "$pkg" -target /
test -d "$app"
pkgutil --pkg-info "$receipt" >/dev/null
QT_QPA_PLATFORM=offscreen "$app/Contents/MacOS/AI Video Dubber" --smoke-test
if $bundled; then
  QT_QPA_PLATFORM=offscreen "$app/Contents/MacOS/AI Video Dubber" --bundle-smoke-test
fi
