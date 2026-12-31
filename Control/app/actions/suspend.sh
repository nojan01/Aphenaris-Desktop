#!/bin/sh
case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-en}}}}" in
  de*) title=Bereitschaft; prompt="Den Rechner in Bereitschaft versetzen?"; cancel=Abbrechen; error="Bereitschaft ist derzeit nicht verfügbar." ;;
  *) title=Suspend; prompt="Suspend this computer?"; cancel=Cancel; error="Suspend is currently unavailable." ;;
esac
zenity --question --default-cancel --title="$title" --text="$prompt" --ok-label="$title" --cancel-label="$cancel" || exit 0
systemctl suspend || zenity --error --text="$error"
