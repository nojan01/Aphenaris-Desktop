#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
chmod 755 "$tmp"
base="$tmp/usr/share/velunaris-installer/Installer"
mkdir -p "$base" "$tmp/DEBIAN" "$tmp/usr/share/applications" "$tmp/usr/share/doc/velunaris-installer"
cp aphenaris-installer_1.0.0~rc1_all.deb "$base/"
cp transition.py "$base/setup_user.py"
for name in velunaris-install.py updates.py update_core.py; do ln -s setup_user.py "$base/$name"; done
cp ../LICENSE "$tmp/usr/share/doc/velunaris-installer/copyright"
cat > "$tmp/DEBIAN/control" <<META
Package: velunaris-installer
Version: 1.0.0~rc1
Architecture: all
Maintainer: N. Jander <36399468+nojan01@users.noreply.github.com>
Depends: python3, python3-gi, zenity, pkexec, apt
Description: Aphenaris Desktop migration assistant
META
cat > "$tmp/usr/share/applications/local.aphenaris.Migration.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Aphenaris Migration
Exec=/usr/bin/python3 /usr/share/velunaris-installer/Installer/setup_user.py
Icon=system-software-update
Categories=Settings;
DESKTOP
dpkg-deb --root-owner-group -Znone -b "$tmp" velunaris-installer_1.0.0~rc1_all.deb
python3 "$base/setup_user.py" --simulate
