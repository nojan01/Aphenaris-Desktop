# Kernelstartprotokoll

Über das Aphenaris-Logo oder die GNOME-Anwendungsübersicht öffnen. Die Zeitangaben zählen ab dem Start des Kernels. Das Journal enthält auch spätere Meldungen bis zur letzten Aktualisierung. Der vorherige Start ist nur verfügbar, wenn sein Protokoll gespeichert wurde.

Die Suche ignoriert Groß- und Kleinschreibung. Fehler umfassen die Prioritäten 0 bis 3, Warnungen die Priorität 4. Alle Meldungen zeigt auch Informationen und Debugmeldungen, soweit gespeichert.

Bei fehlendem Zugriff kann einmalig journalctl über pkexec aufgerufen werden. Nur die angezeigte Sitzung wird gelesen. Beim Aktualisieren oder Startwechsel wird wieder ohne erhöhte Rechte angefragt. Die Anwendung speichert keine Kopie.
