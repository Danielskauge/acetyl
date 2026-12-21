#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .build
root=$(mktemp -d .build/package-XXXXXX)
app="$root/usr/share/acetyl"
mkdir -p "$root/DEBIAN" "$app/Audio" "$root/usr/share/applications" "$root/usr/bin"
install -m 644 ubuntu/acetyl.py ubuntu/acetyl.svg "$app/"
install -m 644 Audio/*.wav "$app/Audio/"
cat > "$root/DEBIAN/control" <<'PKG'
Package: acetyl
Version: 1.0.0
Architecture: all
Section: utils
Priority: optional
Maintainer: Danielskauge <55944781+Danielskauge@users.noreply.github.com>
Homepage: https://danielskauge.github.io/acetyl/
Depends: python3 (>= 3.10), python3-pyqt5, python3-pyqt5.qtmultimedia, libqt5multimedia5-plugins, qtwayland5, libqt5svg5, libnotify-bin, pulseaudio-utils, sound-theme-freedesktop, libglib2.0-bin
Description: Focus timer with a visual target and optional ambient sound
PKG
cat > "$root/usr/bin/acetyl" <<'BIN'
#!/bin/sh
exec /usr/bin/python3 /usr/share/acetyl/acetyl.py "$@"
BIN
chmod 755 "$root/usr/bin/acetyl"
cat > "$root/usr/share/applications/acetyl.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Acetyl
Comment=One focus point, one work session
Exec=acetyl
Icon=/usr/share/acetyl/acetyl.svg
Terminal=false
Categories=Utility;
DESKTOP
dpkg-deb --root-owner-group --build "$root" .build/Acetyl.deb
