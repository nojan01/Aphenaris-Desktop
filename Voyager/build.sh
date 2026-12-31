#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=$tmp/usr/share/aphenaris-voyager
app=local.aphenaris.Voyager
mkdir -p "$tmp/DEBIAN" "$tmp/usr/bin" "$base/locale/en/LC_MESSAGES"
chmod 755 "$tmp"
install -m755 voyager.py "$base/"
install -m644 ../i18n/language.py "$base/"
install -m644 "$app.svg" folder.svg transfers.py usage.svg diskusage.py checksums.py bookmarks.py batchrename.py duplicates.py archives.py columns.py foldersync.py syncdialog.py properties.py panels.py preview.py style.css "$base/"
msgfmt -c en.po -o "$base/locale/en/LC_MESSAGES/voyager.mo"
ln -s ../share/aphenaris-voyager/voyager.py "$tmp/usr/bin/aphenaris-voyager"
install -Dm644 "$app.desktop" "$tmp/usr/share/applications/$app.desktop"
install -Dm644 "$app.metainfo.xml" "$tmp/usr/share/metainfo/$app.metainfo.xml"
mkdir -p "$tmp/usr/share/swcatalog/xml"
bash catalog.sh > "$tmp/usr/share/swcatalog/xml/aphenaris-voyager.xml"
install -Dm644 "$app.svg" "$tmp/usr/share/icons/hicolor/scalable/apps/$app.svg"
install -Dm644 README.md "$tmp/usr/share/doc/aphenaris-voyager/README.md"
install -Dm644 copyright "$tmp/usr/share/doc/aphenaris-voyager/copyright"
cat > "$tmp/DEBIAN/control" <<CONTROL
Package: aphenaris-voyager
Conflicts: velunaris-voyager
Replaces: velunaris-voyager
Version: 0.4.19
Architecture: all
License: GPL-2.0-or-later
Section: utils
Maintainer: N. Jander <aphenaris@localhost>
Depends: 7zip, bubblewrap, tar, gzip, xz-utils, bzip2, python3, python3-gi, gir1.2-gtk-4.0 (>= 4.12), gvfs, gvfs-backends, gvfs-daemons, udisks2, pkexec, poppler-utils, gir1.2-gdkpixbuf-2.0
Recommends: gnome-terminal, gnome-text-editor
Description: Aphenaris multi-pane GTK4 file manager (preview)
CONTROL
deb=aphenaris-voyager_0.4.19_all.deb
dpkg-deb --root-owner-group -b "$tmp" "$deb"
sha256sum "$deb" > "$deb.sha256"
