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
export AVD_EXPECTED_BUILD_VERSION
AVD_EXPECTED_BUILD_VERSION=$(python3 -c 'import json; print(json.load(open("dist/native-preview.json"))["version"])')
export AVD_EXPECTED_BUILD_CANDIDATE
AVD_EXPECTED_BUILD_CANDIDATE=$(python3 -c 'import json; print(int(json.load(open("dist/native-preview.json"))["candidate"]))')
if [[ $AVD_EXPECTED_BUILD_CANDIDATE == 1 ]]; then
  receipt='hu.robczart.aivideodubber'
  pkg="dist/AI-Video-Dubber-${AVD_EXPECTED_BUILD_VERSION}-macOS-arm64.pkg"
fi
test -f "$pkg"
(cd dist && shasum -a 256 -c "$(basename "$pkg").sha256")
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
label=Preview
if [[ $AVD_EXPECTED_BUILD_CANDIDATE == 1 ]]; then label=$AVD_EXPECTED_BUILD_VERSION; fi
python3 -m source.installed_files "dist/AI-Video-Dubber-${label}-macOS-arm64-inventory.json" "$app"
pkgutil --pkg-info "$receipt" >/dev/null
installed_version=$(pkgutil --pkg-info "$receipt" | sed -n 's/^version: //p')
test "$installed_version" = "${AVD_EXPECTED_BUILD_VERSION%%-*}"
QT_QPA_PLATFORM=offscreen "$app/Contents/MacOS/AI Video Dubber" --smoke-test
if $bundled; then
  QT_QPA_PLATFORM=offscreen "$app/Contents/MacOS/AI Video Dubber" --bundle-smoke-test
fi
