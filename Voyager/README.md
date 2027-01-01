# Aphenaris Voyager 0.4.21

Eigenständige GTK4-Vorschau für Debian 13 mit GNOME. Keine Übernahme von SpaceFM-Code.
Start über die Anwendungen oder `aphenaris-voyager`. Die Zuordnung für Ordner lässt sich im Installationsassistenten wählen.

- Dateisystem / öffnet das Wurzelverzeichnis. Strg+L fokussiert die Adresszeile, Strg+H zeigt versteckte Dateien.
- 1, 2 und 4 wählen die Aufteilung. Strg+T öffnet einen Tab, Strg+W schließt ihn. Die cyanfarbene Umrandung zeigt die aktive Seite.
- Laufwerke kommen aus dem GIO-VolumeMonitor. Anklicken hängt verfügbare Volumes ein. Das Auswurfsymbol hängt sie aus. Keine Rohdatenträgerverwaltung und kein physisches Ausschalten.
- Rechtsklick auf einen lokalen Ordner oder der Schlossknopf öffnet die Administratoransicht über GVfs und Polkit. Bei verweigertem Lesezugriff erscheint das Angebot automatisch. Voyager startet nie als root. Die orange Markierung gilt für den Tab. „Beenden“ wechselt ins persönliche Verzeichnis und leert den Tabverlauf. Andere Tabs und die systemseitige Zwischenspeicherung von Berechtigungen bleiben davon unabhängig.
- Im Administratormodus ist nur Navigation vorgesehen. Keine Dateiänderungen und kein Start externer Programme aus dieser Ansicht.
- F5 kopiert eine reguläre Datei in den Nachbarbereich derselben Zeile, F6 verschiebt sie. Kein Überschreiben. F7 erstellt Ordner, F8 verschiebt nach Bestätigung in den Papierkorb. Änderungen nur lokal. Ordnerkopien, Mehrfachauswahl, Rekursive Suche und eingebettetes Terminal sind noch offen.

## Entwicklung

Mit gettext und dpkg-dev das Paket über ./build.sh bauen. python3 test.py benötigt eine grafische Benutzersitzung. Der Test verwendet ein temporäres Verzeichnis.

## Vorschau

F3 oder der Knopf ganz rechts in der Werkzeugleiste schaltet die Vorschau um. Die Trennlinie verändert die Breite. Ein Klick auf eine lokale Datei zeigt ein unterstütztes Bild (bis 64 MiB), die erste PDF-Seite oder den Textanfang (bis 64 KiB, UTF-8). Keine Vorschau für symbolische Links, Administratoransichten und entfernte GIO-Adressen.

## Ansichten
Links startet die Kachelansicht mit Bildminiaturen, rechts die Detailansicht. Mit dem Raster- oder Listensymbol neben dem Pfad wechselt jeder Tab unabhängig. Der Stift oder Strg+L ermöglicht die direkte Pfadeingabe. Die Lupe filtert Dateinamen im aktuellen Ordner. F4 öffnet die gewählte lokale Datei im GNOME-Texteditor. Das Terminalsymbol öffnet GNOME Terminal im aktuellen lokalen Verzeichnis. Diese beiden Programme sind optionale Paketempfehlungen. Speicherbalken zeigen den belegten Anteil.

## Lizenz
Im Menü „Über Voyager und Lizenz“ steht die Lizenz des Programmcodes (GPL-2.0-or-later). Die Bediengrafiken stehen ebenfalls unter GPL-2.0-or-later, das Handbuch unter CC BY 4.0. Die AppStream-Metadaten beziehen sich mit project_license auf den Programmcode. Die lokale DEB-Ansicht von PackageKit kann unabhängig davon „Unbekannte Lizenz“ melden.

## Eigenschaften und Ordnergrößen
Rechtsklick → Eigenschaften oder Alt+Enter zeigt die Metadaten des gewählten Eintrags. „Weitere Dateiinformationen“ listet die abgerufenen GIO-Attribute auf. Fehlende Zeitstempel werden entsprechend gekennzeichnet. Bei symbolischen Links gelten die Angaben für den Link selbst.

„Ordnergröße berechnen“ ermittelt für lokale Ordner den belegten Speicher rekursiv auf demselben Dateisystem. Der Vorgang lässt sich abbrechen. Bei fehlenden Rechten wird ein Fehler angezeigt. Die Detailansicht behält das Ergebnis für den aktuellen Verzeichniseintrag bis zum Neuladen. Nach Änderungen bei Bedarf neu berechnen.

Die Kachelansicht passt die Spaltenzahl an die verfügbare Breite an. Bildminiaturen erhalten größere Kacheln als reine Ordnersymbole.

## Spalten
Rechtsklick auf die Kopfzeile der Detailansicht öffnet die Spaltenauswahl. Der Name bleibt sichtbar. Die Auswahl gilt für alle Tabs und wird unter $XDG_CONFIG_HOME/aphenaris-voyager/columns.json gespeichert. „Standard wiederherstellen“ zeigt wieder Name, Größe und Änderungsdatum. Bei vielen Spalten horizontal scrollen. Lange Kachelnamen belegen bis zu zwei Zeilen. Der vollständige Name steht im Tooltip.

## Breite und Reihenfolge
In der Detailansicht die Trennlinie am rechten Spaltenrand ziehen, um die Breite zu ändern. Zum Verschieben eine Überschrift mit der linken Maustaste auf die gewünschte Zielspalte ziehen. Die markierte Position gilt beim Loslassen. Auswahl, Reihenfolge und Breiten werden gemeinsam für alle Tabs gespeichert. „Standard wiederherstellen“ setzt alle drei zurück und passt den Namen wieder automatisch an den verfügbaren Platz an.

## Sortierung und Bildgröße
Ein Klick auf eine Spaltenüberschrift sortiert aufsteigend, ein weiterer absteigend. Die Sortierung gilt pro Tab, Ordner stehen vor Dateien. Unbekannte Werte bleiben innerhalb ihrer Gruppe am Ende. Die Spalte Größe verwendet für Ordner den in den Eigenschaften berechneten Speicherbedarf.

In der Kachelansicht stellt der Schieberegler unten die Bildminiaturen für alle Tabs zwischen 50 und 180 Prozent ein. Der Knopf daneben setzt auf 100 Prozent zurück. Die Größe wird im Konfigurationsordner von Voyager gespeichert.

## GNOME
Voyager öffnet übergebene Ordner und markiert übergebene Dateien. Die optionale D-Bus-Aktivierung über org.freedesktop.FileManager1.service ist benutzerspezifisch. Zur Rückkehr zu Nautilus den eigenen Voyager-Diensteintrag unter ~/.local/share/dbus-1/services entfernen, org.gnome.Nautilus.desktop wieder als Standard für inode/directory wählen und neu anmelden. Der AppStream-Katalog des installierten Pakets liefert GNOME Software die Projektlizenz für spätere lokale Updates.

## Mehrfachauswahl
Strg+Klick fügt einen Eintrag hinzu oder entfernt ihn aus der Auswahl. Umschalt+Klick wählt einen Bereich, Strg+A alle sichtbaren Einträge. Die Statuszeile zeigt die Anzahl an. F5 und F6 übertragen die Auswahl in den Nachbarbereich, F8 verschiebt sie nach Bestätigung in den Papierkorb. Kopierte Ordner sind zunächst nur für den Benutzer zugänglich. Vorhandene Ziele werden nicht überschrieben. Bei Laufzeitfehlern können vorherige Schritte bereits ausgeführt sein. Die Dateivorschau und Einzelobjekt-Eigenschaften setzen genau einen ausgewählten Eintrag voraus.

### Aktivierung für lokale Dateilinks

Nach der Installation ab Version 0.3.4 im Projektordner für das eigene Benutzerkonto ausführen. Einen bereits vorhandenen Dienst eines anderen Dateimanagers vorher prüfen. Die Befehle überschreiben ihn nicht.

```sh
dir="${XDG_DATA_HOME:-$HOME/.local/share}/dbus-1/services"
mkdir -p "$dir"
cp -n org.freedesktop.FileManager1.service "$dir/"
cmp org.freedesktop.FileManager1.service "$dir/org.freedesktop.FileManager1.service" &&
    xdg-mime default local.aphenaris.Voyager.desktop inode/directory &&
    busctl --user call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus ReloadConfig
```

Der explizite Reload ist besonders wichtig, wenn das Dienstverzeichnis neu angelegt wurde. Ein bereits laufender Dateimanager kann die Schnittstelle bis zum Ende seiner Sitzung halten. Nach Abschluss von Dateioperationen seine Fenster schließen. Bei geschlossenem Voyager „Im Ordner anzeigen“ testen und mit `busctl --user list | grep org.freedesktop.FileManager1` prüfen, wer die Anfrage bearbeitet. Beim Entfernen des eigenen Diensteintrags ebenfalls ReloadConfig ausführen.

Rechtsklick auf die Auswahl und „Kopieren“ (Strg+C). Im Zielbereich auf freie Fläche rechtsklicken und „Einfügen“ wählen (Strg+V). Bei Rechtsklick auf einen einzelnen Ordner gilt dieser als Ziel. F5 kopiert wie bisher in den zweiten Bereich. Vorhandene Dateien werden nicht überschrieben.

## Ziehen und Ablegen
Innerhalb von Voyager verschiebt Ziehen auf demselben Dateisystem und kopiert zwischen Dateisystemen. Strg erzwingt Kopieren, Umschalt fordert Verschieben an. Auf einen Ordner ziehen oder im freien Bereich ablegen. Aus anderen Anwendungen werden lokale Dateien kopiert. Strg+X schneidet innerhalb von Voyager aus. Erst Strg+V verschiebt. Bei Konflikten bietet „Beide behalten“ nummerierte Namen für die gesamte Auswahl an. Beim Kopieren in denselben Ordner wird direkt nummeriert.

Im Kontextmenü öffnet „Verschieben“ eine Zielordnerauswahl. „Neuer Ordner“ erstellt bei einem einzelnen angeklickten Ordner einen Unterordner, sonst einen Ordner im aktuellen Bereich.

F1 oder „F1 Hilfe“ unten links öffnet die Übersicht der Funktionstasten, Tastenkombinationen und Mausaktionen.
F8, Entf oder „Löschen“ im Kontextmenü verschiebt die Auswahl nach Bestätigung in den Papierkorb. Die Sprache wird beim Start aus Aphenaris Control → Desktop → Sprache übernommen.

F2 oder Rechtsklick → Umbenennen ändert den Namen einer einzelnen lokalen Datei oder eines Ordners. Bei Dateien bleibt die Endung zunächst unmarkiert. Eingabe bestätigt, Esc bricht ab. Vorhandene Ziele werden nicht überschrieben.

## Ordner synchronisieren
In zwei nebeneinanderliegenden Bereichen die lokalen Ordner öffnen. In der Viereransicht gilt das Paar in der aktiven Zeile. „Ordner synchronisieren“ in der Werkzeugleiste oder im Optionsmenü öffnen. Richtung und Methode wählen, dann „Vergleich starten“. Der Schnellvergleich (Standard) prüft relative Namen, Größen und Änderungszeiten ohne Dateiinhalt. Bei gleicher Größe und gleicher Änderungszeit können inhaltliche Änderungen unentdeckt bleiben. Dafür den Inhaltsvergleich wählen. Beide Verfahren berücksichtigen Unterordner und versteckte Dateien unabhängig vom Suchfilter. Den Vergleich kann man abbrechen. Die Vorschau prüfen und erst dann „Synchronisation starten“ wählen. Auch leere Ordner lassen sich übernehmen.

Voyager – Öffne zwei Dateibereiche und wähle „Ordner synchronisieren“. Stelle Richtung und Vergleichsmethode ein, gib einen Profilnamen ein und klicke auf „Profil speichern“. Später wählst du das Profil aus und klickst auf „Profil laden“. Prüfe beide angezeigten Pfade, starte den Vergleich und kontrolliere das Ergebnis. Erst „Synchronisation starten“ überträgt Dateien. „Profil löschen“ entfernt nur die gespeicherten Einstellungen.
Standardmäßig werden fehlende Einträge auf beiden Seiten zur Ergänzung ausgewählt. Die Richtungsauswahl oben ändert die Vorauswahl. Ein Ordner schaltet seinen Teilbaum mit um. Bei unterschiedlichem Inhalt ist zunächst „Überspringen“ eingestellt. Die Zeit allein entscheidet nie, welche Datei gewinnt. Ersetzungen erfordern eine zusätzliche Bestätigung. Es gibt keine automatische Löschung. Verknüpfungen, Spezialdateien und Typkonflikte werden ausgelassen.

Bereits abgeschlossene Aktionen bleiben bei Abbruch oder Fehler erhalten. Vor einem neuen Versuch die Ordner erneut vergleichen. Voyager gleicht Dateiinhalte ab. Eigentümer, ACLs und erweiterte Attribute werden nicht synchronisiert.

Den senkrechten Trennsteg zwischen den Dateibereichen mit der linken Maustaste nach links oder rechts ziehen. In der Viereransicht verschieben sich beide Zeilen gemeinsam. Voyager merkt sich das Breitenverhältnis.

### Schnellansicht / Quick Look

Eine lokale Datei in der Listen- oder Symbolansicht auswählen und die Leertaste drücken. Leertaste oder Esc schließt die Schnellansicht. F3 schaltet unabhängig davon die Seitenvorschau um. Unterstützt werden Bilder bis 64 MiB, die erste PDF-Seite und die ersten 64 KiB von Textdateien. Im Administratormodus ist die Vorschau deaktiviert.

Select a local file in list or grid view and press Space. Press Space or Esc to close Quick Look. F3 toggles the preview sidebar independently. Supported previews include images up to 64 MiB, the first PDF page and the first 64 KiB of text files. Preview is disabled in administrator mode.

### Archive / Archives

Lokale Dateien und Ordner im selben Verzeichnis auswählen, rechts klicken und „Komprimieren …“ wählen. Name und Format festlegen. „Hier entpacken“ und „Entpacken nach …“ erstellen einen neuen Unterordner mit dem Archivnamen. Bestehende Ziele bleiben unverändert. ZIP und 7z unterstützen AES-256 mit Passwort. Für ZIP nur druckbare ASCII-Zeichen verwenden. Bei 7z lassen sich auch die Dateinamen verschlüsseln. Beim Entpacken fragt Voyager bei Bedarf nach dem Passwort. RAR wird nicht unterstützt.

Select local files and folders in one directory and choose “Compress…” from the context menu. Set a name and format. “Extract here” and “Extract to…” create a new subfolder named after the archive. Existing destinations are preserved. ZIP and 7z support AES-256 password protection. Use printable ASCII for ZIP. With 7z you can also encrypt file names. Voyager prompts for a password when needed during extraction. RAR is unsupported.

ZIP, 7z — Debian 7zip (/usr/share/doc/7zip/copyright)
TAR, TAR.GZ, TAR.XZ, TAR.BZ2 — Python tarfile, GNU tar, gzip, xz-utils, bzip2
Extraction sandbox — Bubblewrap (/usr/share/doc/bubblewrap/copyright)

### Duplikatsuche / Duplicate search

Im aktiven lokalen Ordner „Optionen → Doppelte Dateien finden“ wählen und die Suche starten. Voyager vergleicht Größe und SHA-256 der Dateien in Unterordnern auf demselben Dateisystem. Versteckte Einträge sind optional. Leere Dateien und symbolische Links werden übersprungen, Hardlinks nur einmal gezählt. Ein Klick auf einen Pfad öffnet den Ordner in einem neuen Tab und markiert die Datei. Die Suche löscht nichts.

Choose Options → Find duplicate files in a local folder and start the search. Voyager compares size and SHA-256 across subfolders on the same filesystem. Hidden items are optional. Empty files and symbolic links are skipped and hard links counted once. Click a path to open its folder in a new tab with the file selected. The search never deletes files.

### Mehrfachumbenennung / Batch rename

Mehrere Einträge im selben lokalen Ordner auswählen und F2 drücken oder im Kontextmenü „Umbenennen“ wählen. {name} steht für den bisherigen Namen nach dem Suchen und Ersetzen, {n} nummeriert in Anzeigereihenfolge. Urlaub_{n} mit Startwert 1 und drei Stellen ergibt Urlaub_001.jpg, Urlaub_002.jpg usw. Standardmäßig bleibt die letzte Dateiendung erhalten. Bei Konflikten ist das Umbenennen gesperrt. Tritt während der Ausführung ein Fehler auf, versucht Voyager, bisherige Änderungen zurückzunehmen.

Select multiple items in one local folder and press F2 or choose Rename from the context menu. {name} uses the current name after search and replace. {n} numbers items in display order. Holiday_{n} starting at 1 with three digits produces Holiday_001.jpg, Holiday_002.jpg and so on. The last file extension is kept by default. Conflicts block renaming. If an operation fails, Voyager attempts to undo completed changes.

### Favoriten und Ordnerfarben / Favorites and folder colors

Rechtsklick auf einen lokalen Ordner → „Zu Favoriten hinzufügen“ oder eine der sechs Farben wählen. Das letzte Symbol der Farbzeile stellt die Standardfarbe wieder her. Das × neben einem Favoriten entfernt nur den Verweis. Voyager speichert die Pfade in der Benutzerkonfiguration unter aphenaris-voyager/folders.json. Beim Umbenennen oder Verschieben in Voyager werden sie angepasst. Externe Änderungen werden nicht verfolgt.

Right-click a local folder to add it to Favorites or select one of six colors. The last icon resets the color. The × beside a favorite removes only the shortcut. Voyager stores paths in aphenaris-voyager/folders.json in your user configuration and updates them when you rename or move folders in Voyager. External changes are not tracked.

### Geschlossene Tabs / Closed tabs

Strg+Umschalt+T oder „Optionen → Geschlossenen Tab wieder öffnen“ stellt den zuletzt geschlossenen Tab wieder her. Pro Fenster bleiben bis zu 20 Tabs bis zum Schließen des Fensters im Speicher. Administrator-Tabs sind ausgenommen. Ist der ursprüngliche Dateibereich ausgeblendet, wird der aktive verwendet. Der Filtertext bleibt erhalten. Eine Suche in Unterordnern startet erst wieder mit Enter.

Ctrl+Shift+T or “Options → Reopen closed tab” restores the most recently closed tab. Each window remembers up to 20 tabs in memory until it closes. Administrator tabs are excluded. If the original pane is hidden, the active pane is used. The filter text is restored. Press Enter to repeat a recursive search.

### Prüfsummen / Checksums

Eine lokale Datei wählen und per Rechtsklick „Prüfsummen“ öffnen. Einen Hexwert oder eine einzelne Zeile aus einer GNU-Prüfsummendatei einfügen. Voyager erkennt das Verfahren anhand der Länge. Zwei Dateien mit Strg auswählen, um ihre Prüfsummen direkt zu vergleichen. SHA-256 ist voreingestellt. SHA-512, SHA-1 und MD5 stehen ebenfalls zur Verfügung. Das Kopiersymbol übernimmt den angezeigten Wert in die Zwischenablage.

Right-click a local file and choose Checksums. Paste a hexadecimal digest or a single GNU checksum line. Voyager detects the algorithm by length. Ctrl-select two files to compare their checksums directly. SHA-256 is the default. SHA-512, SHA-1 and MD5 are also available. The copy button copies the displayed value to the clipboard.

### Speicherplatzanalyse / Disk usage

„Optionen → Speicherplatzanalyse“ untersucht den aktuellen Ordner. Alternativ einen Ordner rechts anklicken oder das Balkensymbol neben einem lokalen Laufwerk wählen. Die obere Anzeige bezieht sich auf das Dateisystem. Die Balken darunter zeigen die Anteile am belegten Platz des lesbaren Ordnerinhalts, größte Einträge zuerst. Türkis steht für Ordner, Violett für Dateien. Ein Klick auf einen Ordner analysiert ihn, ein Klick auf eine Datei markiert sie in einem neuen Tab. Versteckte Dateien werden berücksichtigt, Hardlinks einmal gezählt. Symbolische Links und andere Dateisysteme werden ausgelassen. Abbrechen beendet die Analyse ohne Änderungen.

Options → Disk usage scans the current folder. Alternatively, right-click a folder or click the bar chart beside a local drive. The top bar represents the filesystem. Below it, entries are ranked by their share of allocated space in the readable folder contents. Cyan represents folders and purple represents files. Click a folder to analyze it or a file to select it in a new tab. Hidden files are included, hard links counted once. Symbolic links and other filesystems are excluded. Cancel stops the scan without making changes.

### Ansicht beim Start / Startup view

Voyager merkt sich die Sichtbarkeit der Vorschau (F3), die Anzahl der Dateibereiche und die Symbol- oder Detailansicht des zuletzt aktiven Tabs je Bereich. Die Einstellung enthält keine Ordnerpfade.

Voyager remembers preview visibility (F3), pane count and the last active tab’s grid or list view in each pane. This setting stores no folder paths.

### Warteschlange / Transfer queue

Kopieren und Verschieben über F5/F6, die Zwischenablage, das Kontextmenü und Ziehen mit der Maus werden pro Fenster in Eingangsreihenfolge ausgeführt. Die Warteschlange unten aufklappen, um einzelne wartende Aufträge zu pausieren oder zu entfernen. Ein pausierter Auftrag an erster Stelle wartet auf „Fortsetzen“. Der Fortschritt bezieht sich auf die aktuelle Datei. Beim Kopieren wird zwischen 1-MiB-Blöcken pausiert. Das Umbenennen beim Verschieben innerhalb eines Dateisystems ist ein einzelner, nicht unterbrechbarer Schritt. Pausen gelten für die laufende Sitzung. Das Fenster bleibt bis zum Abschluss der Warteschlange geöffnet.

Copies and moves from F5/F6, clipboard, context menu and drag and drop run in submission order per window. Expand the bottom queue to pause or remove waiting jobs. A paused job at the front waits for Resume. Progress refers to the current file. Copying can pause between 1 MiB blocks. A same-filesystem rename is a single uninterrupted step. Pauses apply to the current session. The window stays open until the queue finishes.
