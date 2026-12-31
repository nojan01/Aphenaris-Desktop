# Aphenaris 1.0.0 RC1 · Testkandidat

Nur aus einer geprüften Dateiliste exportieren. Im Projektstamm mit einem neuen Zielordner beginnen.

    python3 Installer/public-source.py /tmp/aphenaris-release
    cd /tmp/aphenaris-release/Aphenaris-1.0.0-rc1
    bash assets/wallpapers/Kollektion/render.sh
    bash Boot/build.sh
    bash Login/build.sh
    cmake -S Pulsar/src -B /tmp/aphenaris-qt -DCMAKE_BUILD_TYPE=Release
    cmake --build /tmp/aphenaris-qt
    (cd /tmp/aphenaris-qt && cpack -G DEB)
    cp /tmp/aphenaris-qt/weckpilot-qt6_0.5.4_amd64.deb Pulsar/
    bash Installer/build.sh
    python3 Installer/test_updates.py

Debian 13 mit den bisherigen Bauwerkzeugen einschließlich GCC, libpng, FFmpeg, gettext, PyGObject, Plymouth, dconf und GLib verwenden. Der Installer baut Systemmonitor, Voyager und Control mit. Dash to Dock liegt als Debian-Baupaket mit zugehörigen Quellarchiven vor. Der Installer ergänzt mit Pulsar/package-metadata.sh die AppStream-Beschreibung (0.5.4) ohne das Programm zu verändern. Pulsar 0.5.4 ist eine MIT-Beigabe mit Quellstand unter Pulsar/src. CMake, CPack, dpkg-dev, libmpg123-dev, libsndfile1-dev und Qt 6 Widgets und Network werden zum Bau von Pulsar benötigt.

Nur den geprüften Export und die daraus erzeugten sechs Pakete verwenden. Keine automatische Veröffentlichung. Vor Signatur alle Prüfsummen, Lizenzen und Produktnamen überprüfen. Die signierten Quellen mit den Binärdateien am gleichen Ort und ohne zusätzliche Zugangshürde anbieten. Kein Quellarchiv aus der privaten Historie verwenden. RC1 als Vorabversion v1.0.0-rc1 kennzeichnen. Debian-Paketversion 1.0.0~rc1. Keine alten Release-Assets öffentlich umschalten. Wer das Repository wechselt, muss auch das Updateziel überprüfen.
