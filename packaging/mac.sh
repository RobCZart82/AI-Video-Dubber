#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
pkgbuild --component "dist/AI Video Dubber.app" --install-location /Applications \
  --identifier hu.robczart.aivideodubber.preview --version 0.1.0 \
  dist/AI-Video-Dubber-Preview-arm64.pkg
