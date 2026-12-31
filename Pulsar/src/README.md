# Aphenaris Pulsar · 0.5.1

Native Testversion für amd64 mit Debian 12 als Build-Basis. Sie aktualisiert frühere Qt-Versionen, lässt die frühere Tauri-App installiert und verwendet eine eigene Konfiguration. Zum Wechsel die bisherige App vollständig beenden und deren Autostart deaktivieren. Die Qt-App prüft beim Start, ob die bisherige App läuft. Ein späterer Start der alten App lässt sich damit nicht verhindern.

## Bedienung

**Letzte Fensterposition merken** unter Einstellungen → Anzeige aktivieren und übernehmen. Unter GNOME Wayland WeckPilot einmal mit × beenden, neu starten und an die gewünschte Stelle ziehen. Bei aktivierter Option nutzt die App unter Wayland XWayland, falls verfügbar. Unter X11 wird die Position direkt gespeichert. Bei fehlendem Monitor wird das Fenster auf dem Hauptbildschirm platziert. Nach dem Ausschalten verwendet die App ab dem nächsten Start wieder die normale Fensteranbindung.

**Space** unter Einstellungen → Farben kombiniert einen statischen Sternenhimmel mit einem violetten Nebel. Die Displayfarbe tönt den Himmel. Zurücksetzen stellt die ursprünglichen Farben wieder her. Die Leuchtfarbe bleibt frei wählbar.

- Mit **+** einen Wecker anlegen. Einmalige Alarme gelten für den nächsten passenden Wochentag. Ohne „Nur einmal“ wiederholt sich der Alarm wöchentlich.
- Links unter der Uhr stehen „Wecker verwalten“ und der nächste aktive Termin einschließlich Schlummerzeit. Ein Klick öffnet die Liste. Häkchen schalten einzelne Alarme an oder aus. Doppelklick öffnet den Editor. Dort stehen zehn Klänge, Vorschau, Ziellautstärke, bis zu 30 Sekunden Einblendzeit und 0 bis 30 Minuten Schlummerdauer zur Verfügung. 0 Minuten deaktiviert Schlummern.
- Gleichzeitig fällige Alarme erscheinen nacheinander. Verpasste Alarme werden beim nächsten Start nachgeholt. Bei wiederkehrenden Alarmen wird nur der zuletzt ausstehende Weckvorgang nachgeholt.
- **Einstellungen → Anzeige** bietet 12/24 Stunden, Deutsch/Englisch, vier Größen und zeitgesteuerte Dimmung. Gleiche Anfangs- und Endzeit bedeutet ganztägige Dimmung.
- **Einstellungen → Farben** zeigt eine Live-Vorschau. Grün, Cyan und Gelb gelten für alle Vorlagen. Gehäuse und Display lassen sich pro Vorlage einzeln anpassen und zurücksetzen. Eine eigene Gehäusefarbe ersetzt die Holzmaserung bis zum Zurücksetzen. „Übernehmen“ speichert die Änderungen.
- **⌄** blendet das Fenster aus. Erneut über das Menü starten, um es einzublenden. Das Hauptfenster hat keine Titelleiste. Zum Verschieben die Ziffern mit der linken Maustaste ziehen. **×** beendet die App. Auch beim Start mit `--hidden` muss der Prozess zum Klingeln weiterlaufen.
## Eigene Wecktöne und Testalarm

**Datei wählen** öffnet die Auswahl für lokale MP3- und WAV-Dateien. Die App speichert den Pfad je Wecker. Die Datei muss beim Wecken lesbar sein. Bei einem Fehler verwendet die App einen eingebauten Ersatzton. Unterstützt werden Mono und Stereo mit 8 bis 192 kHz.

**Bis zum Stoppen** ist voreingestellt. Für einen automatischen Stopp das Häkchen entfernen und die Abspieldauer als Stunden, Minuten und Sekunden wählen. Kürzere Dateien werden wiederholt. Nach Ablauf endet der Alarm ohne automatisches Schlummern. Die Einblendzeit beträgt höchstens die halbe Abspieldauer und maximal 30 Sekunden.

**Anhören** spielt vier Sekunden zur Vorschau. **Testalarm starten** verwendet die gewählte Lautstärke, Einblendung und Dauer ohne Speichern. „Test beenden“ stoppt den Test jederzeit. Vor wichtigen Terminen die Ausgabe hörbar überprüfen.

WeckPilot versucht nacheinander PipeWire (pw-play), PulseAudio (pacat) und ALSA (aplay). Eines dieser Werkzeuge genügt. Die App lädt libsndfile für WAV und MP3 bei Bedarf. Als weiterer MP3-Decoder steht libmpg123 zur Verfügung, falls installiert. FFmpeg wird nur für die optionalen Testdateien verwendet.

## Datenübernahme

Unter **Einstellungen → System & Energie → Aus WeckPilot Linux importieren** die Vorschau prüfen. Die Qt-App liest die frühere WebKit-Datenbank im Benutzerprofil schreibgeschützt. Bereits bekannte Alarm-IDs werden übersprungen. Der Import ersetzt Anzeige- und Nachtoptionen und ergänzt die Weckerliste. Bestehende Qt-Einstellungen werden vor dem Import als datierte .bak-Datei neben der Konfiguration gesichert. Energieoptionen bleiben unverändert.

Der einzelne Alarm aus dem Qt-Prototyp wird beim ersten Laden übernommen. Die Qt-Konfiguration liegt standardmäßig in `~/.config/WeckPilotQt/WeckPilot.conf`.

## System und Energie

- Autostart startet die App bei der nächsten grafischen Anmeldung im Hintergrund.
- Standby verhindern nutzt systemd-inhibit bei vorgemerkten Alarmen.
- Das Cinnamon-Desklet liest auf Wunsch `~/.config/weckpilot/next-alarm.json`.
- Der optionale Wake-Helper wird mit der alten App geteilt. Die Schaltflächen für Installation und Entfernung wirken nach der Systembestätigung sofort und systemweit. Einen bereits installierten Helper weiterverwenden. Bei aktivierter Aufweckoption schreibt die Qt-App den gemeinsamen Zeitplan in `/var/lib/weckpilot/schedule.json`. Nur eine App sollte diesen Zeitplan verwalten.
- Vor der Rückkehr zur alten App die Aufweckoption und den Qt-Autostart abschalten, Änderungen übernehmen und die Qt-App beenden. Den gemeinsamen Helper dabei installiert lassen.

Ein erfolgreicher Test der Zeitplanung belegt kein Aufwachen auf anderer Hardware. Audio, Energiesparmodus und Aufwachen vor wichtigen Terminen am Zielrechner testen.

## Kompatibles DEB für amd64

Für Debian 12, Debian 13 und die Ubuntu-24.04-Basis von Linux Mint 22.3 gegen Debian 12 mit Qt 6.4.2 bauen. Bei einem normalen Build auf Debian 13 ermittelt CPack neuere Mindestversionen. Die ursprünglichen Abhängigkeiten eines solchen Builds dürfen nicht einfach herabgesetzt werden.

Für Folgeversionen steht ein Build-Rezept mit Debian 12 bereit. Aus dem Projektverzeichnis mit Docker BuildKit ausführen:

```bash
docker build --platform linux/amd64 -f Dockerfile.bookworm --output type=local,dest=build/bookworm .
```

Alternativ die folgenden Befehle direkt auf Debian 12 ausführen. Für die Installation auf Mint muss die Ubuntu-Komponente Universe verfügbar sein.

## Bauen und prüfen

```bash
sudo apt install build-essential cmake pkg-config qt6-base-dev qt6-wayland libsndfile1-dev libmpg123-dev python3 libglib2.0-bin dpkg-dev
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
ctest --test-dir build --output-on-failure
(cd build && cpack -G DEB)
dpkg-deb -x build/weckpilot-qt6_0.5.1_amd64.deb build/stage
python3 integration.py build/stage/usr/bin/weckpilot-qt6
(cd build && ./weckpilot-qt6 --self-test -platform wayland)
```

Der Selbsttest zeigt Dialoge und stumme Probealarme mit temporären Daten. Die Integrationstests verwenden eine synthetische WebKit-Datenbank. Die Helper-Tests ersetzen rtcwake durch eine Simulation.

## Aphenaris Pulsar
Das Farbschema „Pulsar · Transparent“ verwendet die Transparenz des Compositors. Hinter der Uhr bleiben laufende Animationen, wechselnde Hintergrundbilder und andere Fenster sichtbar. Unter Einstellungen → Farben kann ein deckendes Schema gewählt werden. Paketname, Autostart und Speicherort der Weckzeiten bleiben für Updates von WeckPilot Qt6 erhalten.
