#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=$tmp/usr/lib/aphenaris-monitor
doc=$tmp/usr/share/doc/aphenaris-monitor
id=local.aphenaris.Monitor
mkdir -p "$tmp"/{DEBIAN,usr/{bin,share/{applications,icons/hicolor/scalable/apps,polkit-1/actions}}} "$doc" "$base"
install -m755 main.py gpu-access "$base"
install -m644 drive_smart.py inventory.py device_inventory.py details.py hardware_inventory.py panels.py readings.py ../i18n/language.py "$base"
cp -r collector "$base/"
find "$base" -name '*.pyc' -delete
ln -s ../lib/aphenaris-monitor/main.py "$tmp/usr/bin/aphenaris-atlas"
ln -s ../lib/aphenaris-monitor/main.py "$tmp/usr/bin/aphenaris-monitor"
install -m644 "$id.desktop" "$tmp/usr/share/applications/"
install -Dm644 "$id.metainfo.xml" "$tmp/usr/share/metainfo/$id.metainfo.xml"
mkdir -p "$tmp/usr/share/swcatalog/xml"
{ echo "<components origin=\"aphenaris\">"; sed "1d; /<id>/a\  <pkgname>aphenaris-monitor</pkgname>" "$id.metainfo.xml"; echo "</components>"; } >"$tmp/usr/share/swcatalog/xml/aphenaris-monitor.xml"
install -m644 monitor.svg "$tmp/usr/share/icons/hicolor/scalable/apps/$id.svg"
install -m644 "$id.policy" "$tmp/usr/share/polkit-1/actions/"
install -m644 ../LICENSES/{MIT-Hardwaretest,MIT-GPUTaskman,BSD-NVML,TMFMC-NOTICE} /usr/share/common-licenses/{GPL-2,Apache-2.0} README.md "$doc"
cat > "$doc/copyright" <<'EOF'
Aphenaris Monitor © 2026 N. Jander. GPL-2.0-or-later. See GPL-2.
hardware_inventory.py and device_inventory.py from Ubuntu-Stresstest © 2026 Norbert Jander. See MIT-Hardwaretest.
TMFMC collector integration: see TMFMC-NOTICE and Apache-2.0.
Adapted GPUTaskman 0.9.0: see MIT-GPUTaskman.
NVIDIA Python bindings: see BSD-NVML.
EOF
cat > "$tmp/DEBIAN/control" <<'EOF'
Package: aphenaris-monitor
Version: 0.1.11
Architecture: all
License: GPL-2.0-or-later AND MIT AND Apache-2.0 AND BSD-3-Clause
Section: utils
Priority: optional
Maintainer: Norbert Jander <36399468+nojan01@users.noreply.github.com>
Depends: python3 (>= 3.11), python3-gi, gir1.2-gtk-4.0, python3-cairo, python3-gi-cairo, pkexec, polkitd, dmidecode, util-linux, udev, iproute2
Recommends: pciutils, ethtool, usbutils
Suggests: ipmitool, bolt, fwupd
Description: Aphenaris Atlas GTK4 system monitor with optional GPU telemetry
EOF
dpkg-deb --root-owner-group -b "$tmp" .
