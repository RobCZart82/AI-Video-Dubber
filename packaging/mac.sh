#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir "$stage/root"
ditto "dist/AI Video Dubber.app" "$stage/root/AI Video Dubber.app"
pkgbuild --analyze --root "$stage/root" "$stage/components.plist"
plutil -replace 0.BundleIsRelocatable -bool NO "$stage/components.plist"
identifier=hu.robczart.aivideodubber.preview
pkg="dist/AI-Video-Dubber-Preview-arm64.pkg"
if [[ ${AVD_INSTALLER_CANDIDATE:-0} == 1 ]]; then
  identifier=hu.robczart.aivideodubber
  pkg="dist/AI-Video-Dubber-${AVD_BUILD_VERSION:?Missing build version}-macOS-arm64.pkg"
fi
pkgbuild --root "$stage/root" --component-plist "$stage/components.plist" \
  --install-location /Applications --identifier "$identifier" \
  --version "${AVD_VERSION_NUMBER:-0.1.10}" "$pkg"
checksum=$(shasum -a 256 "$pkg" | awk '{print $1}')
printf '%s  %s\n' "$checksum" "$(basename "$pkg")" > "$pkg.sha256"
pkgutil --expand "$pkg" "$stage/check"
python3 - "$stage/check/PackageInfo" <<'PY'
import sys
import xml.etree.ElementTree as ET

info = ET.parse(sys.argv[1]).getroot()
if info.get("install-location") != "/Applications" or info.findall("./relocate/bundle"):
    raise SystemExit("Unexpected install location or relocatable bundle")
PY
