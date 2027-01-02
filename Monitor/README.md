# Aphenaris Atlas 0.1.11

Die Befehle `aphenaris-atlas` und `aphenaris-monitor` öffnen die Übersicht mit den Live-Diagrammen. Mit `aphenaris-atlas --system` erscheinen die Systemdetails.

Mit bash build.sh bauen und das DEB installieren. Der Systemmonitor läuft als normaler Benutzer.
„Weitere Messwerte freischalten“ fordert über Polkit für maximal 30 Minuten Zugriff auf Hardwaredaten einschließlich Seriennummern (DMI), lokale IPMI-Sensoren und zusätzliche DRM-Zähler an.
Auch in einer Remotesitzung (z. B. RDP) muss ein Administrator jede Freigabe über einen Polkit-Agenten bestätigen. Inaktive lokale Sitzungen bleiben gesperrt.
Die Freigabe endet beim Schließen oder mit „Zugriff beenden“. Es werden keine Kennwörter gespeichert.
Unter „Grafik“ zeigt Atlas für jede GPU die Verläufe von Auslastung, Speicher und Temperatur. Klicke bei mehreren Karten auf eine Vergleichszeile, um die Karte auszuwählen. Die letzten 60 Messpunkte bleiben pro Karte erhalten. Klicke auf eine Kachel für weitere Details wie Speichertakt, Lüfter, Leistungsgrenze und PCIe-Datendurchsatz, soweit verfügbar. „Keine Berechtigung“ kennzeichnet verweigerten Zugriff. „Nicht unterstützt“ bezeichnet Zähler, die der Treiber oder die verwendete Schnittstelle nicht anbietet. „Kein Messwert“ bedeutet, dass die Ursache unklar ist oder gerade kein Wert vorliegt. Lücken im Verlauf sind keine Nullwerte.
Intel-Speicher ist eine Schätzung aus sichtbaren Clients, geteilte Puffer können mehrfach zählen.
CPU package bezeichnet die CPU-Pakettemperatur. Die Netzwerkübersicht addiert alle Schnittstellen außer lo, einschließlich VPN.

Build with bash build.sh and install the DEB. Only the hardware helper requests privileges via Polkit.
Use “Unlock more metrics” for up to 30 minutes. Close the window or select “End access” to stop.
Graphics tracks load, memory and temperature for each GPU. With multiple GPUs, click a comparison row to select a card. Atlas keeps the last 60 samples per card. Click a tile for available details including memory clock, fan speed, power limit and PCIe throughput. “Permission denied” indicates refused access. “Unsupported” means the driver or interface does not provide that counter. “No reading” means the reason is unknown or no sample is available right now. Gaps in charts are not zero readings. Intel client memory may count shared buffers twice.
Network totals include virtual interfaces except lo.

GTK4 frontend © 2026 N. Jander, GPL-2.0-or-later.
The collector directory is a snapshot from TMFMC 1.0.17-3. See collector/UPSTREAM.md.

Die Netzwerkansicht verwendet die dezimalen Einheiten und das Messintervall der oberen Leiste (ohne Control 2 s). Die Messfenster starten unabhängig voneinander. Kurzzeitige Spitzen können deshalb abweichen.
Network rates use the panel's decimal units and sampling interval (2 s without Control). Independent sampling windows can produce different readings for short bursts.

Kacheln öffnen eine Momentaufnahme. Über „Neu einlesen“ aktualisieren. Download und Upload zeigen beide alle Schnittstellen außer lo. Unter Linux kann die Linkgeschwindigkeit bei WLAN fehlen.
Tiles open snapshots. Use Refresh to update. Both traffic tiles list all interfaces except lo. Wi-Fi link speed may be unavailable.
Hardware inventory adapted from https://github.com/nojan01/Ubuntu-Stresstest (0.3.33), MIT, © 2026 Norbert Jander. See MIT-Hardwaretest.

## Atlas · System

Unter System eine Kategorie wählen und bei Bedarf neu einlesen. Über das Atlas-Menü wird direkt System geöffnet. Messwerte und Kennungen lokal betrachten. Vor dem Teilen von Screenshots Seriennummern, WWNs, MAC- und IP-Adressen unkenntlich machen. DMI und IPMI werden bei der Freigabe einmalig abgefragt. Für neue Firmwaredaten die Freigabe beenden und erneut erteilen.
Die Geräteerkennung aus nojan01/Ubuntu-Stresstest (hardwaretest/core/device_inventory.py, Git-Blob 9e327a744db2f376a88673e2537596dd9d2c9dc9) steht unter MIT. Siehe MIT-Hardwaretest.

System → Firmware zeigt lokal verfügbare Versionsangaben aus BIOS, CPU, DMI, PCI, Netzwerkkarten, Fibre Channel, Grafikkarten, Laufwerken, Thunderbolt und optional fwupd. Kein Updateabruf oder Flashen. Bei unterdrückten oder fehlenden Angaben sind nicht alle Komponenten sichtbar.
