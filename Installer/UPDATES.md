# Aphenaris Updates · Debian 13

Im Anwendungsmenü **Aphenaris aktualisieren** starten oder in Control unter **Installation → Aktualisierungen** prüfen. Für das private Repository benötigt das Benutzerkonto Zugriff auf nojan01/Aphenaris-Desktop sowie die GitHub-CLI. Bei Bedarf mit `gh auth login` anmelden. Control speichert keine GitHub-Zugangsdaten.

Die Anwendung prüft beim Öffnen das von GitHub als Latest geführte Release. Im privaten Testkanal ist dies RC2. Entwürfe bleiben ausgeschlossen. Nur der RC2-Client prüft bei fehlender stabiler Veröffentlichung (HTTP 404) zusätzlich den festgelegten Tag v1.0.0-rc2. Auch dann sind Signatur und Paketprüfung erforderlich. Sie vergleicht die Versionen installierter Pakete mit dpkg. Nur ausgewählte Updates werden geladen. Der Prüfschlüssel befindet sich im Installer. Nach Signaturprüfung werden SHA-256, Paketname, Version und Architektur geprüft. Nach der APT-Simulation fordert Polkit die Freigabe an. Der Installationshelfer nimmt nur Paketnamen und einen Datenstrom an. Er prüft den signierten Katalog und alle Pakete erneut in einem privaten Verzeichnis und wiederholt die APT-Simulation vor der Installation. Paketentfernungen sind ausgeschlossen. APT kann erforderliche Abhängigkeiten installieren. Vor Boot-Updates die Stromversorgung sicherstellen.

Desktop, Control, App-Manager, Kernelprotokoll, Dock, Orbit, Design und Hintergründe sind eine gemeinsame Installation. Beim Wechsel von 0.6.0 einmal den Assistenten abschließen und neu anmelden. Ab 0.6.3 aktualisiert der Updater das bestehende Profil direkt. Voyager, Pulsar, Anmeldung und Bootdesign besitzen eigene Paketversionen.

## Wechsel des Updatekanals

Für den Wechsel von 0.6.x den Installer 1.0.0~rc2 einmal manuell aus dem neuen Repository installieren und das Benutzerprofil über den Assistenten aktualisieren. Die bisherige Installation kennt nur den alten Kanal. Vorhandene optionale Komponenten unter Installation prüfen. Der öffentliche Prüfschlüssel bleibt erhalten.

## Erste Installation und Vertrauensanker

Das erste Installer-Paket aus einer vertrauenswürdigen Quelle beziehen. Den SHA-256-Wert des öffentlichen PEM-Schlüssels separat abgleichen. Der Installer legt den öffentlichen Schlüssel unter /usr/share/aphenaris-installer/Installer/release.pem ab. Den privaten Schlüssel getrennt sichern und nie in Git oder einen Release aufnehmen. Bei Verlust oder Kompromittierung einen neuen Prüfschlüssel außerhalb des Update-Kanals verteilen.

## Veröffentlichung

Jede stabile Veröffentlichung enthält einen vollständigen Stand der unterstützten Pakete. Im Projektstamm mit `python3 Installer/make-release.py --source QUELLARCHIV.tar.gz PFAD_ZUM_PRIVATEN_SCHLÜSSEL AUSGABE PAKET1.deb PAKET2.deb …` das Manifest updates.json und die abgetrennte Ed25519-Signatur updates.sig erzeugen. Das Skript kontrolliert die Signatur mit dem eingebetteten öffentlichen Schlüssel. Das Quellarchiv, alle genannten Pakete und die beiden Dateien gemeinsam als Entwurf hochladen. Erst nach Prüfung als letzten stabilen Release markieren. Paketversionen niemals für abweichende Inhalte wiederverwenden. Der Prüfer verhindert Downgrades, aber keine Verzögerung von Updates durch das Zurückhalten neuer Releases.

Für die Entwicklung zuerst im Ordner assets/wallpapers/Kollektion das Skript render.sh ausführen. Die großen abgeleiteten Auflösungen und private Vergleichsbilder sind nicht im Repository. Danach im Projektstamm `bash Installer/build.sh`, `python3 Installer/test_updates.py` und `bash Installer/test-package.sh` ausführen. Die Pulsar-Quellen liegen als Stand unter Pulsar/src.

## Quellstand pro Release

Für die Veröffentlichung ausschließlich den geprüften Export nach [PUBLIC-BUILD.md](../PUBLIC-BUILD.md) verwenden. Der private Git-Verlauf enthält ausgeschlossene Altbestände. Die Signierauswahl ist auf die sechs Desktop-Pakete begrenzt.
Der signierte Katalog enthält auch die Prüfsumme des Quellarchivs. Das Archiv mit allen Paketen
für dieselben Empfänger zugänglich halten. Bei neuen Versionen die Versionsnummer anpassen.
Control/debian-source enthält die Debian-Quellen zu Dash to Dock einschließlich der Patches.
Vor der öffentlichen Freigabe den Build aus dem Archiv prüfen, die offenen Punkte in RECHTE.md
klären und separat gebaute Pakete samt Abhängigkeiten prüfen.
Den privaten Schlüssel nie hochladen.

## Wechsel von Velunaris zu Aphenaris

Der bisherige private Kanal liefert einmalig den signierten Migrationsassistenten.
Er ersetzt den bisherigen Installer. Nach Bestätigung werden die installierten Desktop-Komponenten
durch die Aphenaris-Pakete ersetzt. Bei Abbruch lässt sich „Aphenaris Migration“ erneut starten.
Bei installiertem Bootdesign werden GRUB und initramfs neu erzeugt. Stromversorgung sicherstellen.
Nach Abschluss abmelden und erneut anmelden. Für weitere Updates ist Zugriff auf das private
Repository nojan01/Aphenaris-Desktop erforderlich. Persönliche Symbole bleiben im Benutzerprofil.
Die frühere Erweiterung wird unter ~/.local/state/aphenaris/installer/legacy aufbewahrt.

Ab 0.6.14 enthält das signierte Manifest zusätzlich optionalPackages für den Systemmonitor. Ältere Clients prüfen weiterhin die fünf bekannten Pakete. Nach dem Update des Installers erneut prüfen, um einen bereits installierten Monitor zu aktualisieren. Bei einer Neuinstallation bleibt er abgewählt.

## Wiederherstellung ab installiertem 0.6.15-Client

Der privilegierte Helfer simuliert den Auftrag und sichert vor dem Paketwechsel die aktuell installierten, ausgewählten Aphenaris-Pakete mit dpkg-repack unter /var/backups. Stimmen die Versionen nicht oder scheitert die Sicherung, beginnt kein Paketwechsel. Bei einem gemeldeten Installationsfehler mit geändertem Paketstand versucht der Helfer die gesicherten Versionen mit dpkg wieder einzurichten. Das Benutzerprofil hat eine eigene Sicherung und Wiederherstellung in setup_user.py. Die Paketwiederherstellung umfasst keine zusätzlichen Debian-Abhängigkeiten, Stromausfälle, Startfehler oder nachträgliche Funktionsprobleme. Nach Fehlern verbliebene Sicherungen sind nur für Administratoren vorgesehen. Beim Wechsel von 0.6.14 führt noch der alte Client die Installation aus.
