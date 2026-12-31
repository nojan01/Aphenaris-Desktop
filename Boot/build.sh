#!/bin/bash
set -eu
umask 022
cd "$(dirname "$0")"
python3 check.py
for f in postinst prerm grub-defaults; do dash -n "$f"; done
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
chmod 755 "$t"
g=$t/usr/share/aphenaris-boot/grub
p=$t/usr/share/plymouth/themes/aphenaris
mkdir -p "$g" "$p" "$t/DEBIAN"
install -m755 postinst prerm "$t/DEBIAN"
install -m644 grub-defaults "$g/.."
install -m644 modes.py width.py "$g/.."
install -D -m755 99_aphenaris "$t/etc/grub.d/99_aphenaris"
install -m644 theme.txt "$g"
install -m644 aphenaris.{script,plymouth} "$p"
install -m644 ../assets/wallpapers/Kollektion/1920x1080/Deep-Space-1920x1080.png "$p/space.png"
cp "$p/space.png" "$g/"
python3 - "$g" "$p" <<'PY'
import gi,sys
gi.require_version('GdkPixbuf','2.0')
from gi.repository import GdkPixbuf as P
from pathlib import Path
g,p=map(Path,sys.argv[1:])
def svg(file,w,h,body):
 loader=P.PixbufLoader.new_with_type('svg')
 loader.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">{body}</svg>'.encode())
 loader.close()
 loader.get_pixbuf().savev(str(file),'png',[],[])
for name,n in [('brand','APHENARIS'),('debian','DEBIAN 13')]:
 svg(p/(name+'.png'),600,100,f'<text x="300" y="74" text-anchor="middle" fill="#f3f6ff" font-family="Cantarell" font-weight="bold" letter-spacing="13" font-size="76">{n}</text>')
for d,n in [(g,104),(p,512)]:
 P.Pixbuf.new_from_file_at_scale('../assets/aphenaris.svg',n,n,True).savev(str(d/'logo.png'),'png',[],[])
svg(g/'select_c.png',16,16,'<rect width="16" height="16" fill="#1e3155"/>')
svg(p/'track.png',64,8,'<rect width="64" height="8" fill="#293151"/>')
svg(p/'fill.png',640,8,'<linearGradient id="bar"><stop stop-color="#16f4ff"/><stop offset="1" stop-color="#ad51ff"/></linearGradient><rect width="640" height="8" fill="url(#bar)"/>')
PY
cat >"$t/DEBIAN/control" <<'META'
Package: aphenaris-boot
Conflicts: velunaris-boot
Replaces: velunaris-boot
Version: 1.0.11
Architecture: all
License: GPL-2.0-or-later AND CC-BY-4.0 AND LicenseRef-Aphenaris-Logo
Maintainer: Aphenaris <aphenaris@localhost>
Depends: python3, plymouth, plymouth-label, initramfs-tools, grub2-common, grub-common
Description: Aphenaris GRUB and Plymouth artwork for Debian 13
META
install -Dm644 "metadata/catalog.xml" "$t/usr/share/swcatalog/xml/aphenaris-boot.xml"
install -Dm644 "metadata/metainfo.xml" "$t/usr/share/metainfo/local.aphenaris.aphenaris_boot.metainfo.xml"
install -Dm644 ../LICENSE "$t/usr/share/doc/aphenaris-boot/copyright"
install -Dm644 ../LICENSES/GPL-2.0-or-later.txt "$t/usr/share/doc/aphenaris-boot/GPL-2.0-or-later.txt"
install -Dm644 ../LICENSES/CC-BY-4.0.txt "$t/usr/share/doc/aphenaris-boot/CC-BY-4.0.txt"
install -Dm644 ../RECHTE.md "$t/usr/share/doc/aphenaris-boot/RECHTE.md"
install -Dm644 ../MARKEN.md "$t/usr/share/doc/aphenaris-boot/MARKEN.md"
dpkg-deb --root-owner-group --build "$t" aphenaris-boot_1.0.11_all.deb
