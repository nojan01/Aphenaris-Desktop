#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
dpkg-deb -f weckpilot-qt6_0.5.4_amd64.deb Depends | grep -qw libqt6widgets6 || { echo "Missing Qt dependencies. Install dpkg-dev and rebuild Pulsar." >&2; exit 1; }
dpkg-deb -R weckpilot-qt6_0.5.4_amd64.deb "$tmp"
install -m644 src/helpers/{weckpilot-wake-apply,test-wake-apply.sh} "$tmp/usr/share/weckpilot-qt6/helpers/"
install -m644 src/metadata/metainfo.xml "$tmp/usr/share/metainfo/weckpilot-qt6.metainfo.xml"
install -m644 src/metadata/catalog.xml "$tmp/usr/share/swcatalog/xml/weckpilot-qt6.xml"
(cd "$tmp" && find usr -type f -print0 | sort -z | xargs -0 md5sum >DEBIAN/md5sums)
chmod 755 "$tmp"
dpkg-deb --root-owner-group -b "$tmp" "$tmp.deb"
mv "$tmp.deb" weckpilot-qt6_0.5.4_amd64.deb
