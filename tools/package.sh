#!/bin/sh
# Zips both add-ons into dist/ for a Kodi repository or Install from zip file.
set -e
cd "$(dirname "$0")/.."
mkdir -p dist
for addon in skin.pneuma script.pneuma.helper; do
    version=$(sed -n 's/.*<addon id="'"$addon"'"[^>]* version="\([^"]*\)".*/\1/p' "$addon/addon.xml")
    zip -qr "dist/$addon-$version.zip" "$addon" -x '*/__pycache__/*' '*.pyc' '*/.DS_Store'
    echo "dist/$addon-$version.zip"
done
