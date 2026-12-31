#!/bin/bash
set -euo pipefail
umask 022
cd "$(dirname "$0")"
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
base=$root/usr/share/aphenaris-gdm
mkdir -p "$root/DEBIAN" "$base/theme" "$root/usr/share/pixmaps/faces"
for f in ../assets/avatars/*.png; do
 # Keep the PNG small even when GNOME re-encodes it with alpha.
 out="$root/usr/share/pixmaps/faces/aphenaris-${f##*/}"
 ffmpeg -nostdin -loglevel error -i "$f" -vf "scale=w='min(iw,320)':h=-1:flags=lanczos" -frames:v 1 -pix_fmt rgb24 -compression_level 9 "$out"
 test "$(stat -c %s "$out")" -lt 524288
done
install -m644 ../assets/wallpapers/Kollektion/3440x1440/Deep-Space-3440x1440.png "$base/theme/aphenaris-space.png"
install -m644 gdm.css "$base/gdm.css"
sed -e 's/width="512" height="512" viewBox="0 0 32 32"/width="312" height="64" viewBox="0 0 156 32"/' -e 's|</svg>|<text x="39" y="21" fill="white" font-family="Cantarell" font-size="15" font-weight="bold" letter-spacing="2">APHENARIS</text></svg>|' ../assets/aphenaris.svg >"$base/logo.svg"
mkdir "$root/conf"
printf "%s\n" '[org/gnome/login-screen]' "logo='/usr/share/aphenaris-gdm/logo.svg'" >"$root/conf/logo"
dconf compile "$base/logo.db" "$root/conf"
rm "$root/conf/logo"; rmdir "$root/conf"
printf '%s\n' 'user-db:user' 'file-db:/usr/share/aphenaris-gdm/logo.db' 'file-db:/var/lib/gdm3/greeter-dconf-defaults' >"$base/profile"
# Debian's login session starts its required components via desktop entries.
# Only GDM prepends this application directory to XDG_DATA_DIRS.
greeter="$root/usr/share/gdm/greeter/applications"
mkdir -p "$greeter"
cat > "$greeter/org.gnome.Shell.desktop" <<'GREETER'
[Desktop Entry]
Type=Application
Name=GNOME Shell
Exec=/usr/bin/env G_RESOURCE_OVERLAYS=/org/gnome/shell/theme=/var/cache/aphenaris-gdm/theme DCONF_PROFILE=/usr/share/aphenaris-gdm/profile /usr/bin/gnome-shell
Categories=GNOME;GTK;Core;
OnlyShowIn=GNOME;
NoDisplay=true
X-GNOME-Autostart-Phase=DisplayServer
X-GNOME-Provides=panel;windowmanager;
X-GNOME-Autostart-Notify=true
X-GNOME-AutoRestart=false
X-GNOME-HiddenUnderSystemd=true
GREETER
desktop-file-validate "$greeter/org.gnome.Shell.desktop"
cat >"$root/DEBIAN/control" <<'META'
Package: aphenaris-gdm
Conflicts: velunaris-gdm
Replaces: velunaris-gdm
Version: 1.0.5
Architecture: all
License: GPL-2.0-or-later AND CC-BY-4.0 AND LicenseRef-Aphenaris-Logo
Maintainer: Aphenaris <aphenaris@localhost>
Depends: gdm3 (>= 48), gdm3 (<< 49), gnome-shell (>= 48), gnome-shell (<< 49), libglib2.0-bin
Description: Aphenaris login theme and ten space avatars for Debian 13
META
echo 'interest-noawait /usr/share/gnome-shell/gnome-shell-theme.gresource' >"$root/DEBIAN/triggers"
cat >"$root/DEBIAN/postinst" <<'POST'
#!/bin/sh
set -eu
base=/usr/share/aphenaris-gdm
dest=/var/cache/aphenaris-gdm/theme
install -d -m755 "$dest"
ln -sf "$base/theme/aphenaris-space.png" "$dest/aphenaris-space.png"
for mode in dark light; do
 css=gnome-shell-$mode.css
 gresource extract /usr/share/gnome-shell/gnome-shell-theme.gresource "/org/gnome/shell/theme/$css" > "$dest/$css.new"
 cat "$base/gdm.css" >> "$dest/$css.new"
 chmod 644 "$dest/$css.new"
 mv "$dest/$css.new" "$dest/$css"
done
POST
cat >"$root/DEBIAN/postrm" <<'POST'
#!/bin/sh
set -eu
case "$1" in remove|purge)
 dest=/var/cache/aphenaris-gdm/theme
 rm -f "$dest"/gnome-shell-dark.css "$dest"/gnome-shell-light.css "$dest"/aphenaris-space.png
 rmdir "$dest" /var/cache/aphenaris-gdm 2>/dev/null || true
;; esac
POST
chmod 755 "$root/DEBIAN/postinst" "$root/DEBIAN/postrm" "$root"
install -Dm644 "metadata/catalog.xml" "$root/usr/share/swcatalog/xml/aphenaris-gdm.xml"
install -Dm644 "metadata/metainfo.xml" "$root/usr/share/metainfo/local.aphenaris.aphenaris_gdm.metainfo.xml"
install -Dm644 ../LICENSE "$root/usr/share/doc/aphenaris-gdm/copyright"
install -Dm644 ../LICENSES/GPL-2.0-or-later.txt "$root/usr/share/doc/aphenaris-gdm/GPL-2.0-or-later.txt"
install -Dm644 ../LICENSES/CC-BY-4.0.txt "$root/usr/share/doc/aphenaris-gdm/CC-BY-4.0.txt"
install -Dm644 ../RECHTE.md "$root/usr/share/doc/aphenaris-gdm/RECHTE.md"
install -Dm644 ../MARKEN.md "$root/usr/share/doc/aphenaris-gdm/MARKEN.md"
dpkg-deb --root-owner-group --build "$root" aphenaris-gdm_1.0.5_all.deb
