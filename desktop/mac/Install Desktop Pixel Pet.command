#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
base="$PWD/payload"
destination="$HOME/Applications/Desktop Pixel Pet.app"
if [[ "$(uname -m)" != arm64 || "$(sw_vers -productVersion | cut -d. -f1)" -lt 14 ]]; then
  echo "Please run on Apple Silicon with macOS 14 or newer, using a native Terminal."
  exit 1
fi
if [[ -e "$destination" ]]; then
  echo "Desktop Pixel Pet is already in ~/Applications. Move the previous copy aside before installing again."
  exit 1
fi
mkdir -p "$HOME/Applications"
stage="$(mktemp -d "$HOME/Applications/.pixel-pet.XXXXXXXX")"
trap 'if [[ "$stage" == "$HOME/Applications/.pixel-pet."* ]]; then rm -rf -- "$stage"; fi' EXIT
echo "Preparing Desktop Pixel Pet for Apple Silicon…"
/usr/bin/ditto -x -k "$base/electron.zip" "$stage"
bundle="$stage/Electron.app"
resources="$bundle/Contents/Resources"
plist="$bundle/Contents/Info.plist"
cp -R "$base/app" "$resources/app"
tar -xzf "$base/python.tar.gz" -C "$resources"
python="$resources/python/bin/python3"
export PYTHONNOUSERSITE=1
unset PYTHONHOME PYTHONPATH
echo "Installing the included Python packages offline…"
"$python" -m pip --isolated install --disable-pip-version-check --no-index --no-cache-dir --no-compile --no-deps "$base"/wheels/*.whl
"$python" -m pip --isolated check
echo "Checking the trained gesture model and photo processor…"
(cd "$resources/app/source" && "$python" -B verify_mac.py)
"$python" - "$plist" <<'PY'
import plistlib,sys
from pathlib import Path
path=Path(sys.argv[1])
info=plistlib.loads(path.read_bytes())
info.update(CFBundleName='Desktop Pixel Pet', CFBundleDisplayName='Desktop Pixel Pet',
            CFBundleIdentifier='local.desktoppixelpet.app', LSUIElement=True,
            LSMinimumSystemVersion='14.0', CFBundleShortVersionString='1.0.0',
            NSCameraUsageDescription='Use hand gestures to play with your pet and optionally take a pet photo.')
path.write_bytes(plistlib.dumps(info))
PY
echo "Applying a local signature and verifying the app…"
/usr/bin/codesign --force --sign - --timestamp=none "$bundle"
/usr/bin/codesign --verify "$bundle"
mv "$bundle" "$destination"
echo "Installed in $destination"
open "$destination"
