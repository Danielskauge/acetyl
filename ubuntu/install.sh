#!/bin/sh
set -eu
cd "$(dirname "$0")"
dest="$HOME/.local/share/acetyl"
apps="$HOME/.local/share/applications"
mkdir -p "$dest/Audio" "$apps"
install -m 644 ../Audio/*.wav "$dest/Audio/"
install -m 644 acetyl.py acetyl.svg "$dest/"
cat > "$apps/acetyl.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Acetyl
Comment=One focus point, one work session
Exec=/usr/bin/python3 "$dest/acetyl.py"
Icon=$dest/acetyl.svg
Terminal=false
Categories=Utility;
DESKTOP
echo 'Installed Acetyl. Open it from the Applications menu.'
