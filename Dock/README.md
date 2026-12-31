# Aphenaris · Aurora Dock

Interner Prototyp für Debian 13, GNOME Shell 48 und Wayland. Die Erweiterung ergänzt Dash to Dock am unteren Bildschirmrand. Sie zeichnet einen abgerundeten Hintergrund mit Verlauf von Petrol zu Violett und hebt beim Überfahren das Symbol leicht an. Die Vergrößerung (standardmäßig 18 Prozent) respektiert die Animationseinstellung von GNOME.

Dash to Dock verwaltet Favoriten, Programmstarts und Fenster. Das Paket enthält nur die in Installer/public-icons.txt ausgewählten Programmsymbole. Siehe [Rechteübersicht](../RECHTE.md).

## Dock im Fenster ausprobieren

Im Ordner Dock startet `./test.sh window` eine eigene GNOME-Sitzung mit Testfavoriten und geöffneten Aurora-Einstellungen. Das Fenster nutzt XWayland. Zum Beenden das gesamte Testfenster schließen. Jeder Start verwendet ein neues temporäres Profil. Die Einstellungen des normalen Desktops bleiben erhalten.

- **Aphenaris-Symbole** schaltet die lokalen SVG-Entwürfe ein oder aus. Die Zuordnung in `src/icons.js` verwendet Desktop-IDs. `prepare.sh` übernimmt nur SVG-Dateien aus dem Projekt.
- **Transparenz** reicht von 0 % (deckend) bis 100 % (durchsichtig). Symbole bleiben sichtbar.
- **Symbolvergrößerung** reicht von 0 bis 60 % zusätzlich. Bei deaktivierten GNOME-Animationen wechselt die Größe sofort. Transparenz und Trennlinien sind unabhängig vom Zoom.
- **Trennlinien** werden nach der gewählten Symbolnummer gesetzt. Auf „Trennlinie einfügen“ klicken. Zum Entfernen dieselbe Nummer wählen und „Trennlinie entfernen“ anklicken. Mehrere Positionen lassen sich kombinieren. Die Linien bleiben beim Umsortieren an ihrer Position. Zum Verschieben die Linie selbst greifen. Eine belegte Position kann keine zweite Linie aufnehmen. Aurora blendet die feste Systemlinie aus.
- **Reihenfolge** mit gedrückter linker Maustaste ändern. Programm, Papierkorb oder App-Raster an die gewünschte Stelle ziehen und an der hellen Markierung loslassen. Escape oder Loslassen außerhalb des Docks bricht ab. Die Reihenfolge gilt für Aurora im aktuellen Profil. „Dock-Reihenfolge zurücksetzen“ übernimmt wieder die GNOME-Reihenfolge. Die Pfeile in den Einstellungen ändern zusätzlich die GNOME-Favoriten.
- **Papierkorb und App-Raster** haben eigene SVGs in `src/icons`. Für den Papierkorb gibt es eine leere und eine gefüllte Variante.

## Isoliert testen

Im Verzeichnis Dock unter Debian 13 mit GNOME 48, Bash, APT und einer Internetverbindung ausführen. Kein sudo erforderlich.

```bash
./test.sh base
./test.sh
```

Der erste Aufruf testet die Debian-Basis allein. Der zweite startet eine virtuelle Wayland-Sitzung mit eigenem Benutzerprofil und D-Bus. Er setzt nur dort das Dock nach unten, die Symbolgröße auf 52 Pixel und die Sichtbarkeit auf dauerhaft. Er ergänzt die Testkopie um probe.js, bewegt den virtuellen Zeiger über ein Symbol und erzeugt preview.png. Danach zieht der Test App-Raster, Papierkorb, Dateien und eine Trennlinie an neue Positionen. after.png zeigt die Anordnung. Weitere Prüfungen betreffen Escape und den Klick auf das Raster. Das zuerst ausgegebene temporäre Verzeichnis enthält auch log und errors. Es bleibt zur Auswertung erhalten.

Das Skript lädt das Binärpaket gnome-shell-extension-dashtodock 100-2 per APT, prüft die SHA-256-Summe und entpackt es nur ins Testprofil. GNOME lädt es über XDG_DATA_DIRS als Systemerweiterung, damit die getestete Version feststeht. Bei einem Versionswechsel die Prüfsumme und den Test erneut prüfen.

## Nächste Tests

- Favoriten anheften und umsortieren, zwei Fenster einer Anwendung öffnen und gezielt wechseln.
- Automatisches Ausblenden, schnelle Mausbewegungen, reduzierte Animationen und mehrere Monitore prüfen.
- Abstand zu Orbit bei unterschiedlichen Skalierungen prüfen.
- Vor einem Test im Benutzerkonto das bisherige Dock deaktivieren und den Rückweg dokumentieren.
