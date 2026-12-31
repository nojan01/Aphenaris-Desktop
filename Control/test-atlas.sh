#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
unzip -q control@aphenaris.local.shell-extension.zip -d "$tmp"
PYTHONPATH="$tmp" XDG_CONFIG_HOME="$tmp/config" GSETTINGS_BACKEND=memory dbus-run-session -- /usr/bin/python3 test-atlas.py
