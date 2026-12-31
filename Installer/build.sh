#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"/..
if [[ ${REUSE_VOYAGER:-0} == 1 ]]; then
    (cd Voyager && sha256sum -c aphenaris-voyager_0.4.19_all.deb.sha256)
else
    bash Voyager/build.sh
fi
if [[ ${REUSE_MONITOR:-0} != 1 ]]; then bash Monitor/build.sh; fi
if [[ ${REUSE_PULSAR:-0} != 1 ]]; then bash Pulsar/package-metadata.sh; fi
python3 Docs/build.py
python3 Control/build.py
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=$tmp/usr/share/aphenaris-installer
app=local.aphenaris.Installer
mkdir -p "$base" "$tmp/DEBIAN" "$tmp/usr/share/applications"
chmod 755 "$tmp"
cp -a --parents Installer/{migrate.py,ding_transfers.py,ding-file-transfers.patch,updates.py,update_core.py,release.pem,setup_user.py,remove.py,system_parts.py,aphenaris-install.py,README.md} \
 Control/control@aphenaris.local.shell-extension.zip Control/src/panel-logo.svg \
 Control/app/{install.py,main.js,runtime.js,local.aphenaris.Control.{svg,desktop.in}} \
 Control/app/actions/{suspend.sh,aphenaris-*.desktop*} \
 AppManager/{manager.py,processes.py,MIT-Process-Manager.txt,*.desktop.in} KernelLog/{kernel_log.py,*.desktop.in} \
 assets/icons/{aphenaris-lock,aphenaris-suspend,local.aphenaris.AppManager}.svg \
 Windows/{gtk3.css,gtk4.css,install.py} Cursor/Aphenaris-Cyan \
 Monitor/aphenaris-monitor_0.1.5_all.deb Pulsar/weckpilot-qt6_0.5.4_amd64.deb Voyager/aphenaris-voyager_0.4.19_all.deb Login/aphenaris-gdm_1.0.6_all.deb Boot/aphenaris-boot_1.0.10_all.deb "$base/"
install -m644 i18n/language.py i18n/vel_text.py i18n/*.json "$base/Installer/"
mkdir -p "$base/Docs"
install -m644 Docs/{help.py,*.html,*.txt,*.desktop.in} "$base/Docs/"
sed '/^python3 build.py$/d' install-desktop.sh >"$base/install-desktop.sh"
chmod 755 "$base/install-desktop.sh"
install -Dm644 Control/src/panel-logo.svg "$tmp/usr/share/icons/hicolor/scalable/apps/$app.svg"
install -Dm644 RECHTE.md "$tmp/usr/share/doc/aphenaris-installer/RECHTE.md"
doc="$tmp/usr/share/doc/aphenaris-installer"
cp LICENSES/{BSD-NVML,MIT-GPUTaskman,MIT-Hardwaretest,TMFMC-NOTICE} /usr/share/common-licenses/Apache-2.0 "$doc/"
cp MARKEN.md LICENSES/CC-BY-4.0.txt AppManager/MIT-Process-Manager.txt Installer/DING-NOTICE LICENSES/GPL-3.txt LICENSES/GPL-2.0-or-later.txt "$doc/"
{ cat LICENSE AppManager/MIT-Process-Manager.txt Pulsar/src/LICENSE Installer/DING-NOTICE Voyager/copyright Control/HINWEISE.md; python3 - <<'PYNOTE'
import zipfile
with zipfile.ZipFile('Control/control@aphenaris.local.shell-extension.zip') as archive:
    print(archive.read('copyright').decode())
    print(archive.read('desktopIconsIntegration.js').decode().split('import ')[0])
PYNOTE
} >"$doc/copyright"
cat >"$tmp/usr/share/applications/$app.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Set up Aphenaris
Name[de]=Aphenaris einrichten
Comment=Install, update or restore the desktop
Comment[de]=Desktop einrichten, aktualisieren oder wiederherstellen
Exec=/usr/bin/python3 /usr/share/aphenaris-installer/Installer/aphenaris-install.py
Icon=$app
Categories=Settings;DesktopSettings;
Terminal=false
DESKTOP
desktop-file-validate "$tmp/usr/share/applications/$app.desktop"
cat >"$tmp/usr/share/applications/local.aphenaris.Updates.desktop" <<'UPDATES'
[Desktop Entry]
Type=Application
Name=Aphenaris Updates
Name[de]=Aphenaris aktualisieren
Exec=/usr/bin/python3 /usr/share/aphenaris-installer/Installer/updates.py
Icon=local.aphenaris.Installer
Categories=Settings;System;
Terminal=false
UPDATES
desktop-file-validate "$tmp/usr/share/applications/local.aphenaris.Updates.desktop"
cat >"$tmp/DEBIAN/control" <<META
Package: aphenaris-installer
Conflicts: velunaris-installer
Replaces: velunaris-installer
Version: 1.0.0~rc2
Architecture: all
License: GPL-2.0-or-later AND CC-BY-4.0 AND LicenseRef-Aphenaris-Logo AND MIT AND GPL-3.0-only AND BSD-1-Clause AND Apache-2.0 AND BSD-3-Clause
Maintainer: Aphenaris <aphenaris@localhost>
Depends: gnome-shell (>= 48), gnome-shell (<< 49), gjs, python3, python3-gi, gir1.2-adw-1, gir1.2-gtk-4.0, gir1.2-gtk-3.0, libglib2.0-bin, dconf-gsettings-backend, dconf-cli, pkexec, apt, dpkg-repack, openssl, ca-certificates, zenity, ffmpeg, gcc, libc6-dev, libpng-dev
Recommends: nautilus, gh
Suggests: gnome-shell-extension-desktop-icons-ng
Description: Aphenaris desktop setup assistant for Debian 13
META
find "$tmp" ! -type l -exec chmod go-w {} +
install -Dm644 "Installer/metadata/catalog.xml" "$tmp/usr/share/swcatalog/xml/aphenaris-installer.xml"
install -Dm644 "Installer/metadata/metainfo.xml" "$tmp/usr/share/metainfo/local.aphenaris.Installer.metainfo.xml"
dpkg-deb --root-owner-group -Zxz -z3 --build "$tmp" Installer/aphenaris-installer_1.0.0~rc2_all.deb
(cd Installer && sha256sum aphenaris-installer_1.0.0~rc2_all.deb >aphenaris-installer_1.0.0~rc2_all.deb.sha256)
