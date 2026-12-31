# Fensterdesign
Für das eigene Konto mit `python3 Windows/install.py` einrichten und mit `python3 Windows/install.py restore` zurückstellen. GTK-Anwendungen anschließend neu öffnen. Vorhandene WhiteSur-CSS-Verknüpfungen werden gesichert. Andere eigene CSS-Dateien bleiben unberührt.

GTK 3 und GTK 4 verwenden native Symbole für Schließen, Minimieren und Maximieren bzw. Wiederherstellen. Modale Dialoge behalten ihre vorgesehenen Funktionen. Anwendungen mit selbst gezeichneten Titelleisten wie manche Electron- und Qt-Programme können abweichen. Die eigenständige Aphenaris-Control-App startet als nicht modales Hauptfenster.

`bash Windows/test.sh` prüft die Ansicht in einer virtuellen GNOME-Sitzung. `bash Control/app/test.sh` prüft die drei Schaltflächen der Control-App.
