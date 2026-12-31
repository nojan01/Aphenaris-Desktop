# Aphenaris · Orbit

Prototyp für Debian 13 mit GNOME 48. Die Suchleiste sitzt unten mittig auf dem Hauptmonitor. Beim Überfahren wird sie deutlicher. Ein Klick aktiviert die Suche. Rechtsklick und „Einfügen“ übernimmt Text aus der Zwischenablage. Die Treffer erscheinen oberhalb des Eingabefelds. Esc leert das Suchfeld und schließt die Auswahlbox.

Über die GNOME-Anwendung Erweiterungen lässt sich Orbit abschalten. Ulauncher bleibt unabhängig nutzbar.

## Suchkürzel

| Kürzel | Beispiel | Funktion |
| --- | --- | --- |
| `*` | `*Wetter Berlin` | Im Web mit DuckDuckGo im Standardbrowser suchen |
| `+` | `+Firefox` | Nur lokal installierte Programme anzeigen |
| `#` | `#Rechnung` | Dateien und Ordner nach Namen suchen |
| `=` | `=(12+3)*4`, `=32 °F in °C` | Rechnen oder umrechnen, Enter kopiert das Ergebnis |
| `?` | `?Bluetooth` | GNOME-Einstellungen, in Control auch Atlas und Nova |
| `:` | `:Rechnung` | Aktiven Zwischenablageverlauf von Control durchsuchen |
| `@` | `@Projekte` | Voyager-Favoriten und GTK-Ordnerlesezeichen |
| `~` | `~Bericht` | Zuletzt verwendete lokale Dateien, sofern von GNOME erlaubt |
| `!` | `!` | GNOME-Systemaktionen mit Bestätigungsdialog |
| Ohne Kürzel | `Firefox` | Auswahlbox mit passenden Programmen, Dateisuche und Websuche anzeigen |

Das Kürzel steht am Anfang. Ein Leerzeichen danach ist optional. `+Firefox` und `+ Firefox` funktionieren gleich.

Mit ↑ und ↓ einen Treffer auswählen und mit Enter bestätigen. Erst beim Bestätigen der Websuche wird der Suchbegriff an DuckDuckGo übergeben.

## Bauen und installieren

```sh
gnome-extensions pack --force --extra-source=search.py --extra-source=calculate.js --extra-source=orbit_index.py src
gnome-extensions install ./orbit@aphenaris.local.shell-extension.zip
```

Nach erneuter Anmeldung mit `gnome-extensions enable orbit@aphenaris.local` aktivieren.

## Dateisuche in Aphenaris Control

Unter Orbit → Dateisuche zwischen Home-Ordner (Standard) und gesamtem Dateisystem ab / wählen. Die Einzelversion verwendet den Home-Ordner. Beide suchen nach Datei- und Ordnernamen einschließlich versteckter Einträge. Alle Suchwörter müssen im Namen vorkommen. Groß- und Kleinschreibung spielen keine Rolle. Inhalte werden nicht gelesen.

Nach Bestätigung öffnet sich ein eigenes Fenster. Klick auf einen Treffer zeigt ihn in Nautilus. Je 100 Treffer erscheint „Weitere Treffer“. Abbrechen beendet die Suche. Das Durchsuchen eingehängter Laufwerke einschließlich Netzlaufwerken kann dauern. Orbit folgt keinen symbolischen Verzeichnislinks und überspringt unzugängliche Ordner sowie /proc, /sys und /dev. Benötigt Python 3, python3-gi, GTK 4, libadwaita und Nautilus.
