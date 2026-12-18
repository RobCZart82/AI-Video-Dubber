#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir "$stage/root"
ditto "dist/AI Video Dubber.app" "$stage/root/AI Video Dubber.app"
pkgbuild --analyze --root "$stage/root" "$stage/components.plist"
plutil -replace 0.BundleIsRelocatable -bool NO "$stage/components.plist"
pkg="dist/AI-Video-Dubber-Preview-arm64.pkg"
pkgbuild --root "$stage/root" --component-plist "$stage/components.plist" \
  --install-location /Applications --identifier hu.robczart.aivideodubber.preview \
  --version "${AVD_VERSION_NUMBER:-0.1.10}" "$pkg"
shasum -a 256 "$pkg" > "$pkg.sha256"
pkgutil --expand "$pkg" "$stage/check"
python3 - "$stage/check/PackageInfo" <<'PY'
import sys
import xml.etree.ElementTree as ET

info = ET.parse(sys.argv[1]).getroot()
if info.get("install-location") != "/Applications" or info.findall("./relocate/bundle"):
    raise SystemExit("Unexpected install location or relocatable bundle")
PY
