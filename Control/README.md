# Aphenaris Control für Debian 13 und GNOME 48

Ein gemeinsames Fenster für Dock, Dock-Optionen, Orbit, Hintergründe und Desktop. Öffnen über die Anwendung Aphenaris Control oder mit `gnome-extensions prefs control@aphenaris.local`. Desktop Icons NG bleibt eine optionale eigenständige Erweiterung.

Am unteren Bildschirmrand unter Dock eine Trennlinie hinter der gewünschten Symbolnummer einsetzen. Den Bereich um die Linie mit der linken Maustaste greifen und an eine freie Lücke ziehen. Escape bricht ab. Rechtsklick öffnet „Trennlinie entfernen“. Die Linien sind positionsgebunden. Alte Platzhalter in den GNOME-Favoriten sind eigenständige Starter.

Im Ordner Control mit `python3 build.py` bauen und mit `./test.sh` in einer separaten GNOME-Sitzung prüfen. Der Test verwendet einen virtuellen Monitor und ein eigenes Benutzerprofil. Die Messwerte stehen in der ausgegebenen temporären Logdatei. Das Paket enthält die bisherigen Module und die angepasste Dock-Basis. Nicht gemeinsam mit deren Einzelversionen aktivieren. Vor Weitergabe HINWEISE.md beachten.

Beim lokalen Wechsel liegen die vorherigen Erweiterungsordner und Einstellungsstände unter ~/.local/state/aphenaris. Für einen Rückwechsel Control deaktivieren, die gesicherten Erweiterungsordner nach ~/.local/share/gnome-shell/extensions zurückverschieben und die vorherige Erweiterungsauswahl aus enabled.txt wiederherstellen. Dann erneut anmelden.

## Symbole ab V5

Unter Dock → Programmsymbole stehen drei Modi zur Wahl. Kreativ zeichnet eigene Motive. Adaptiv rahmt installierte Symbole lokal ein. Original stellt das vorherige Thema wieder her. Die Symbolgenerierung erfolgt ausschließlich lokal auf deinem Computer. Es werden keine Bilder an externe Server übertragen. Die Urheber- und Markenrechte an vorhandenen Programmsymbolen verbleiben bei den jeweiligen Rechteinhabern. Bitte beachte deren Lizenzbedingungen, insbesondere bei der Bearbeitung, kommerziellen Nutzung und Weitergabe generierter Symbole. Vor der Deinstallation auf Original wechseln. Unter Desktop lassen sich die eigenen Ordner-, Geräte- und Dateisymbole abschalten. Die Einstellung wirkt über das GNOME-Symbolthema auch in Dateien. Vorschaubilder und individuell zugewiesene Bilddateien haben Vorrang.

Control überwacht Änderungen mit Gio.AppInfoMonitor. Der Python-Helfer benötigt GTK 3, PyGObject und GdkPixbuf. Die lokalen Themen Aphenaris-Local-A und Aphenaris-Local-B liegen im Symbolordner des Benutzers und werden abwechselnd aktualisiert. Diese privaten Ansichten niemals paketieren. Symbolnamen werden für sichtbare Anwendungen ermittelt. Eigenständig gezeichnete Programmoberflächen, absolute Icon-Pfade und nicht über das Thema geladene Symbole sind davon ausgenommen.

## Eigenständige Anwendung

Nach dem Paketbau mit `python3 app/install.py` die App installieren oder aktualisieren. Sie erscheint unter Aphenaris Control (local.aphenaris.Control) und verwendet dieselben GSettings wie die Erweiterung. Die Erweiterung muss für die Desktop-Effekte aktiv sein. Die alte Datei Aphenaris-Control.desktop ist nur der frühere Starter für den Erweiterungsdialog. Der Test `bash app/test.sh` startet die App zweimal in einem separaten GNOME-Profil.

## Automatischer Hintergrundwechsel ab V9

Unter **Hintergründe** zuerst den Aphenaris-Hintergrund aktivieren. „Automatisch wechseln“ ist anfangs ausgeschaltet. Beim Ausschalten erscheint wieder das feste Motiv. Die Auswahl „Animiert“ steuert die Bewegung im Bild unabhängig von der Überblendung.

- Alle sechs Motive sind vorausgewählt. Mindestens zwei aktivieren, damit der Timer startet. Bei einem Motiv bleibt dieses stehen. Ohne Auswahl erscheint das feste Motiv.
- Die feste Reihenfolge entspricht der Motivliste. Bei zufälliger Auswahl wird das zuletzt gezeigte Motiv ausgeschlossen.
- Die Anzeigedauer beträgt 1 bis 10 080 Minuten (Vorgabe 15 Minuten). Sie beginnt nach dem Übergang. „Jetzt wechseln“ springt direkt zum nächsten Motiv und startet die Anzeigedauer erneut.
- Die Überblendung ist von 0 bis 60 Sekunden in ganzen Sekunden einstellbar. Für 0, 1, 3, 5 und 10 Sekunden gibt es Direktwahltasten. Standard sind 5 Sekunden. Bei 0, gesperrtem Bildschirm oder deaktivierten GNOME-Animationen kann der Wechsel sofort erfolgen.
- Alle Bildschirme zeigen dasselbe Motiv im jeweils passenden Format. Die alte Szene wird während des Übergangs eingefroren. Nur die neue Hintergrundebene wird eingeblendet. Fenster, Dock und Desktop-Icons bleiben davon unabhängig.

Mit `bash test-rotation.sh` den Wechsel in einer eigenen GNOME-Sitzung mit zwei virtuellen Monitoren prüfen. Für den Test mindestens 80 Sekunden einplanen.

## Erscheinungsbild ab V10

„Design“ bündelt die GNOME-Einstellungen für Farbmodus, Akzent und Schrift. Änderungen an diesen Systemwerten bleiben beim Ausschalten des Aphenaris-Designs bestehen. Die Zusatzgestaltung betrifft Control, die Orbit-Dateisuche, Dock, Suchleiste und ausgewählte Shell-Menüs und Dialoge. Bei hohem Kontrast pausiert sie. Fremde Fensterdekorationen bleiben unverändert.

Die Live-Vorschau enthält Beispielsymbole. Sie reagiert auf Dock-Transparenz, Zoom beim Überfahren und Deckkraft der Suche. Die gemeinsamen Farben für GTK und Shell erzeugt appearance.py beim Bau des Pakets.

## Obere Leiste ab V11

Unter Obere Leiste lässt sich die Aphenaris-Erweiterung des vorhandenen GNOME-Panels abschalten. Das Logo öffnet Control, Systemeinstellungen, Aktivitäten und die aktuell verfügbaren GNOME-Systemaktionen. Der App-Name und die Arbeitsflächenanzeige sind einzeln schaltbar. Uhr mit Kalender und Benachrichtigungen links, mittig oder rechts positionieren. Die Transparenz (Vorgabe 22 %) greift bei aktivem Aphenaris-Design. GNOME verwaltet weiterhin die Schnelleinstellungen und den reservierten Bildschirmrand.

## Dock-Funktionstasten ab V12

Unter Dock → Funktionstasten sind Bildschirm sperren, Bereitschaft, Ruhezustand, Abmelden, Neu starten, Ausschalten, Papierkorb und Anwendungen einzeln schaltbar. Systemaktionen werden über die GNOME-Favoriten angeheftet. Ohne installierten Starter ist die entsprechende Aktion deaktiviert. Papierkorb und App-Raster verwenden die vorhandenen Dock-Einstellungen und bleiben unabhängig von den Symbolen auf dem Schreibtisch.

## Navigation ab V13

Der dritte Reiter „Obere Leiste“ enthält Menü, Transparenz, App-Namen, Arbeitsflächenanzeige und Uhr. Die Seite „Dock-Optionen“ nutzt die gleichen Adwaita-Bedienelemente wie die anderen Seiten. Unter „Dock“ bleiben Transparenz, Zoom, Funktionstasten und Reihenfolge.

## Systemauslastung ab V14

Unter Obere Leiste → Systemauslastung lassen sich CPU, Arbeitsspeicher, Upload und Download separat zuschalten. Die Messung erfolgt alle 1 bis 10 Sekunden (Standard 2). Ohne aktive Werte gibt es keinen Messtimer. Bei wenig Platz öffnet das Systemsymbol die Detailansicht.

CPU mittelt über alle Kerne, Wartezeit auf Ein- und Ausgabe zählt als Leerlauf. RAM entspricht MemTotal minus MemAvailable. Upload und Download sind Byte pro Sekunde, summiert über alle Netzwerkschnittstellen außer lo. Bei VPNs und virtuellen Brücken kann derselbe Verkehr auf mehreren Schnittstellen erscheinen. Berechnungstest mit `gjs -m test-metrics.js`.

## App-Manager

Über das Aphenaris-Logo oder optional über Dock → Funktionstasten → App-Manager. Die GNOME-Erweiterung liefert Fenster der eigenen Sitzung. Ohne sie ist die Erkennung über systemd eingeschränkt. Fensterlose Hintergrunddienste und bekannte Autostart-Gruppen werden im Fenstermodus ausgefiltert. Bei normalen Fenstern ist ein manueller Start nicht immer nachweisbar. Beenden sendet SIGTERM, Erzwingen SIGKILL. Beide können ungesicherte Daten verwerfen. Ein Neustart verwendet den installierten Starter.

Im App-Manager setzt **Strg+F** den Fokus in die Suche, **F5** aktualisiert die Liste und **Strg+W** schließt das Fenster.

## Spaces in Control 17

Ein Klick auf Spaces öffnet die zweite Spalte rechts neben dem Menü. Bei Tastaturbedienung öffnet Pfeil rechts die Spalte und Pfeil links schließt sie.

Unter **Aphenaris-Logo → Spaces** zeigt die Zahl neben einer Arbeitsfläche die Zahl ihrer Fenster. Ein Häkchen kennzeichnet die aktive Fläche. Wähle eine Fläche zum Wechseln oder ein Fenster zum Aktivieren. Die Aktion „hierher verschieben“ bezieht sich auf das beim Öffnen des Menüs aktive Fenster. Dauerhaft auf allen Arbeitsflächen sichtbare Fenster erscheinen einmal auf der aktiven Fläche. Die Fensterübersicht öffnet GNOMEs Übersicht zum Ziehen von Fenstern.

**Obere Leiste → Spaces im Aphenaris-Menü** blendet das Untermenü aus oder ein. GNOME verwaltet weiterhin die Anzahl der Arbeitsflächen. Bestehende Tastenkürzel bleiben erhalten. Im Menü funktionieren die Pfeiltasten, Eingabe und Escape.

Der Test `bash Control/test-spaces.sh` startet nach dem Build eine isolierte GNOME-Sitzung mit eigenem Benutzerverzeichnis. Eine lokale Testanwendung simuliert die Installation eines neuen Starters mit zwei Fenstern. Die Prüfung umfasst die automatische Symbolerzeugung, die Dock-Vorschau, den Wechsel der Arbeitsfläche, das Verschieben eines Fensters und die Entfernung des Starters.

## Aktivitätenübersicht ab Control 18

Die GNOME-Arbeitsflächen verwenden in der Übersicht das bereits geladene Standbild des jeweiligen Monitors. Die Vorschau teilt sich die Bildquelle mit dem Desktop. Sie legt keine neue Datei an und schreibt keine GNOME-Hintergrundeinstellungen. Das ursprüngliche GNOME-Motiv bleibt erhalten. Der Speicherbedarf von GNOME selbst kann davon unabhängig bestehen bleiben.

Beim manuellen und zeitgesteuerten Bildwechsel gibt eine gemeinsame Zeitleiste die Deckkraft vor. Die Übersicht übernimmt auch einen laufenden Übergang. Die Motivanimation pausiert dabei. Beim Schließen der Übersicht werden die Vorschauen freigegeben.

Die Tests `bash Control/test-overview.sh` und `bash Control/test-rotation.sh` verwenden zwei virtuelle Monitore mit verschiedenen Seitenverhältnissen. Der erste prüft auch den Einstieg während einer Überblendung und das Abschalten der Erweiterungsfunktion, der zweite den automatischen Wechsel.
