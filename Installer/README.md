# Aphenaris einrichten

Den Assistenten aus dem Projektordner mit `./Installer/aphenaris-install.py` als normaler GNOME-Benutzer unter Debian 13 starten. Das Buildskript benötigt den vollständigen, beschreibbaren Projektordner.

1. Desktop installieren oder aktualisieren wählen. Dock, obere Leiste, Orbit und Hintergrundverwaltung lassen sich einzeln aktivieren. Control und die Hilfsprogramme gehören zur Basisinstallation.
2. Optional Fensterdesign und Mauszeiger auswählen. Bei Konflikten mit eigenen GTK-Anpassungen das Fensterdesign abwählen.
3. Mit Weiter die Zusammenfassung prüfen. Erst die Bestätigung startet die Installation. Anschließend abmelden und erneut anmelden.

## Sicherungen

Vor jedem Lauf speichert der Assistent die betroffenen Programmdateien und ausgewählte GNOME-Einstellungen unter `$XDG_STATE_HOME/aphenaris/installer` (normalerweise `~/.local/state/aphenaris/installer`). Für eine Rückkehr den Assistenten erneut öffnen, den gewünschten Zeitpunkt auswählen und bestätigen. Auch vor diesem Schritt wird der aktuelle Stand gesichert. Änderungen an erfassten Dateien seit dem gewählten Zeitpunkt werden ersetzt. Die Sicherungen bleiben lokal erhalten.

Eigene Dokumente, Hintergrundbilder, Caches und separate Systempakete für GDM, GRUB und Plymouth sind nicht Bestandteil der Wiederherstellung. War Aphenaris vor der ersten Sicherung bereits installiert, führt die erste Sicherung zu dieser Installation zurück.

## Tests

`python3 Installer/test.py` prüft die Bedienung ohne Installation. `bash Installer/test-profile.sh` testet das Installationsskript in einem temporären Benutzerprofil mit separater D-Bus-Sitzung und dconf.

## Eigenständiges Testpaket für Debian 13

Mit `bash Installer/build.sh` entsteht der lokale Paketstand 1.0.0~rc2. Das installierte Paket enthält eine vorgebaute GNOME-Erweiterung. Der Projektordner wird auf dem Zielrechner nicht benötigt. Bei der ersten Einrichtung heißt der Starter „Aphenaris einrichten“. Die Installation des Assistenten nimmt noch keine Desktop-Anpassungen vor.

Im Auswahlfeld „Systempakete für alle Benutzer“ stehen Systemmonitor 0.1.5, Voyager 0.4.19, Pulsar 0.5.4 (amd64), GDM 1.0.6 und Aphenaris Boot 1.0.10 zur Verfügung. Alle fünf sind optional. Erst nach Bestätigung und Administratorfreigabe installiert APT die ausgewählten Pakete. Das Bootpaket benötigt eine bestehende GRUB- und Plymouth-Installation und sichert Startdateien unter /var/backups/aphenaris-boot. Bereits vorhandene gleich alte oder neuere Versionen werden übersprungen. Zur Entfernung der jeweiligen Systemkomponente das entsprechende Paket aphenaris-gdm bzw. aphenaris-boot über die Debian-Paketverwaltung entfernen. Die Pakete sind von der Benutzersicherung unabhängig. Die Entfernung des Assistenten entfernt weder die Systemkomponenten noch die Benutzerinstallation.

Der Test mit `bash Installer/test-package.sh` entpackt das Paket und prüft das Benutzerprofil getrennt. APT-Aufrufe werden simuliert. Keine Freigabe zur öffentlichen Verteilung, siehe RECHTE.md.

## Vollständige Entfernung im Assistenten

Wähle „Aphenaris vollständig entfernen“. Prüfe die systemweiten Pakete und bestätige mit „Endgültig entfernen“. Im aktuellen Konto werden auch generierte Symbolthemen, Bildcache und Installationssicherungen gelöscht. Persönliche Dateien, Profil- und Symbolsicherungen bleiben erhalten. DING bleibt ohne Installationsnachweis erhalten. Gemeinsame Abhängigkeiten und Boot-Sicherungen bleiben bestehen. Starte nach erfolgreicher Entfernung neu.

## Desktop-Dateiaktionen ab 0.6.6

Bei aktivierten Desktop-Symbolen passt der Installer die Dateiübertragung von DING 85 oder Debian 48.1.0-1 nur bei bekannten Originaldateien an. Für die Systemversion wird eine lokale Kopie erstellt. Bei geänderten oder unbekannten Fassungen bleibt der vorhandene Code erhalten. Eine unveränderte lokale Systemkopie wird bei der Entfernung gelöscht. Updates der Systemerweiterung werden in dieser Kopie nicht automatisch übernommen. Bei einer Benutzerinstallation wird der Patch nur bei passendem Dateistand zurückgenommen. Siehe DING-NOTICE.

Seit 0.6.14 öffnet Aphenaris Control zuerst „Installation“. Der Systemmonitor ist unter „Systempakete für alle Benutzer“ einzeln wählbar. Bei vollständiger Entfernung wird er nur mit Installationsnachweis dieses Kontos berücksichtigt.
