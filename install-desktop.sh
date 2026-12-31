#!/bin/bash
# Installation im angemeldeten Benutzerkonto, ohne Root-Rechte.
set -eu
cd "$(dirname "$0")"
if [ "$(id -u)" = 0 ]; then echo "Bitte als Desktop-Benutzer starten." >&2; exit 1; fi
cd Control
python3 build.py
gnome-extensions install --force ./control@aphenaris.local.shell-extension.zip
python3 app/install.py
if [ "${1:-}" != --without-windows ]; then python3 ../Windows/install.py; fi
python3 - <<'PY'
from gi.repository import Gio
shell=Gio.Settings.new('org.gnome.shell')
uuid='control@aphenaris.local'
for key,enabled in [('disabled-extensions',False),('enabled-extensions',True)]:
    current=shell.get_strv(key)
    if (uuid in current)!=enabled:
        if not shell.set_strv(key,current+[uuid] if enabled else [i for i in current if i!=uuid]):
            raise SystemExit('GNOME-Erweiterungen sind gesperrt.')
Gio.Settings.sync()
PY
echo 'Aphenaris ist eingerichtet. Bitte neu anmelden.'
