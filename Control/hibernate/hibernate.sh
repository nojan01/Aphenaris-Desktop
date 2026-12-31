#!/bin/sh
set -eu
available=$(busctl --system call org.freedesktop.login1 /org/freedesktop/login1 org.freedesktop.login1.Manager CanHibernate 2>/dev/null || :)
case "$available" in
    's "yes"'|'s "challenge"') ;;
    *) zenity --warning --title="Ruhezustand" --text="Der Ruhezustand ist derzeit nicht verfügbar." ; exit 1 ;;
esac
zenity --question --default-cancel --title="Ruhezustand" --text="Den Rechner in den Ruhezustand versetzen?\nDie Sitzung wird auf der Festplatte gespeichert und der Rechner ausgeschaltet." --ok-label="Ruhezustand" --cancel-label="Abbrechen" || exit 0
if ! systemctl hibernate; then
    zenity --error --title="Ruhezustand" --text="Der Ruhezustand konnte nicht gestartet werden. Prüfe die Energieeinstellungen und laufende Anwendungen."
    exit 1
fi
