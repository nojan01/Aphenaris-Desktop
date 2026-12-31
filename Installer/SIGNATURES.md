# Signaturen für Aphenaris

Der integrierte Updater verwendet ab 0.6.0 eine Ed25519-Signatur für die vollständige Paketliste und SHA-256 für jedes Paket. Siehe [UPDATES.md](UPDATES.md). Die folgende Anleitung betrifft nur die separate optionale OpenPGP-Signatur eines Direktdownloads.

## Direktdownload

Nach Rechteprüfung und Freigabe mit einem vorhandenen, getrennt verwahrten OpenPGP-Schlüssel signieren. Die folgenden Beispiele benötigen den echten vollständigen Fingerabdruck. Den privaten Schlüssel niemals ins Projekt kopieren.

    bash Installer/sign-release.sh DATEI.deb FINGERABDRUCK
    gpg --armor --export FINGERABDRUCK > aphenaris-release.asc

Das unveränderte Paket, DATEI.deb.asc, den öffentlichen Schlüssel und die Prüfsumme anbieten. Den Fingerabdruck über einen zweiten vertrauenswürdigen Kanal bestätigen. Bei Schlüsselwechsel und Widerruf den Vertrauensweg dokumentieren.

Vor der Installation den öffentlichen Schlüssel prüfen und ausschließlich mit diesem Schlüssel verifizieren. Nur nach unabhängigem Fingerabdruckvergleich fortfahren. Für einen isolierten Schlüsselbund ein leeres Verzeichnis verwenden.

    gpg --show-keys --with-fingerprint aphenaris-release.asc
    gpg --dearmor --output aphenaris-release.gpg aphenaris-release.asc
    gpgv --keyring ./aphenaris-release.gpg DATEI.deb.asc DATEI.deb

Bei einem Fehler nicht installieren. Den öffentlichen Schlüsselbund auf den einen erwarteten Schlüssel beschränken. Die Signatur sagt aus, wer das Paket signiert hat, sofern die Schlüsselzuordnung stimmt. Sie bescheinigt weder Fehlerfreiheit noch Lizenzkonformität.

## Eigene APT-Quelle

Für Updates eine signierte InRelease-Datei oder Release und Release.gpg mit gültigen Paketindizes veröffentlichen. Schlüssel nur dieser Quelle über Signed-By zuordnen. Kein globales Vertrauen und kein trusted=yes. Secure Boot ist ein separates Verfahren.

[Debian apt-secure](https://manpages.debian.org/trixie/apt/apt-secure.8.en.html)
