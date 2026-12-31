# Aphenaris – Rechte und Herkunft · 31.12.2026

Verbindliche Freigabe der eigenen Beiträge siehe LICENSE. Die Lizenzen gelten jeweils nur für eigene Rechte und ersetzen keine Markenfreigabe. Der Prüfstand der Distribution ist in MARKEN.md dokumentiert.

| Gruppe | Rechte und Herkunft |
|---|---|
| Eigener Code, Übersetzungen der Oberfläche, integrierte UI-Grafiken einschließlich Voyager | © 2026 N. Jander, GPL-2.0-or-later, sofern nicht abweichend angegeben. Ausgenommen ist das separat lizenzierte Aphenaris-Logo. |
| Pulsar / WeckPilot Qt6 einschließlich der eigenen Bediengrafiken | MIT, siehe Pulsar/src/LICENSE und Paket weckpilot-qt6. Qt wird aus dem System genutzt. |
| AppManager/processes.py | Übernommen aus dem eigenen Ubuntu Process Manager 0.2.1, Urheberschaft durch N. Jander bestätigt. MIT, siehe AppManager/MIT-Process-Manager.txt. Weitere App-Manager-Dateien unter GPL-2.0-or-later. |
| Dash to Dock 100-2 | GPL-2.0-or-later, Debian-Rechteübersicht einschließlich Übersetzungen im Erweiterungsarchiv. desktopIconsIntegration.js unter BSD-1-Clause von Sergio Costas. Debian-Quellen mit Patches unter Control/debian-source. Siehe Control/HINWEISE.md. |
| Desktop Icons NG | Separater Quellpatch unter GPL-3.0-only. Installer/DING-NOTICE enthält Herkunft und Änderungshinweis. DING selbst wird als Debian-Paket bezogen. |
| Handbuch in Deutsch und Englisch samt generierten HTML-Ausgaben | CC BY 4.0. Das Programm zur Anzeige und der Generator sind GPL-2.0-or-later. |
| Aurora, Deep Space, Eclipse, Nebula V2, Orbital und Polarnacht | CC BY 4.0 für eigene Bildanteile einschließlich Größenvarianten, vorbereiteter Texturen und Hintergründe für Boot und Login. Bildquellen unter assets/wallpapers/Kollektion/Quellen. Animationscode und Shader unter GPL-2.0-or-later. |
| Avatare, Mauszeigergrafik Aphenaris Cyan und Observatorium von Sternenflug | CC BY 4.0 für eigene Bildanteile. Cursor aus eigenen Cairo-Pfaden. Control/src/observatory.png wurde am 30.12.2026 mit OpenAI ImageGen erstellt. Die Digitaluhr zeichnet der GPL-Code separat. |
| Logo | LicenseRef-Aphenaris-Logo gemäß LICENSE. Umfasst das direkt als SVG gezeichnete Raumstationslogo, PNG-Export sowie Panel-, Control-, Installer-, Boot- und Login-Varianten. Unveränderte Weitergabe mit dem Desktop einschließlich Quellen und abgewandelter Versionen ist gestattet. |
| AppStream | Nur die entsprechend gekennzeichneten Metadaten unter CC0-1.0. |

Für die Nutzung von CC-Material den Werktitel bzw. Dateinamen, „Aphenaris — © 2026 N. Jander“, die mitgelieferte Quelle, Lizenz und Änderungen angeben. Beispiel für den unveränderten Hintergrund „Deep Space“ aus Aphenaris 1.0.0 RC2, © 2026 N. Jander, assets/wallpapers/Kollektion/Quellen/Deep-Space.png, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Volltext unter LICENSES/CC-BY-4.0.txt bzw. CC-BY-4.0.txt im Dokumentationsordner.

Die CC-Freigabe bezieht sich nicht auf fremde Marken, extern geladene App-Symbole, private Referenzen, ungeprüfte Entwürfe oder Bildschirmfotos mit fremden Inhalten. Bei KI-unterstützten Motiven werden ausschließlich tatsächlich bestehende eigene Rechte eingeräumt. Die [Nutzungsbedingungen](https://openai.com/policies/eu-terms-of-use/) garantieren keine Einzigartigkeit. Die Zuordnung der Bildquellen ist unten dokumentiert.

Für die Übernahme fremder Teile sind die jeweiligen Originalhinweise maßgeblich. Code und Grafiken werden getrennt nach ihrer Funktion lizenziert. Die Logoerlaubnis beschränkt keine GPL-Rechte am Programm. Die eigene CC-Freigabe erlaubt es nicht, fremde Werke umzuzuweisen.

## Systemmonitor

Die GTK-Oberfläche und der Freigabehelfer stehen unter GPL-2.0-or-later. TMFMC und die Herkunft aus btop++ sind in LICENSES/TMFMC-NOTICE dokumentiert (Apache-2.0). GPUTaskman 0.9.0 und Hardwaretest verwenden MIT, die NVML-Bindings BSD-3-Clause. Siehe LICENSES/MIT-GPUTaskman, LICENSES/MIT-Hardwaretest, LICENSES/BSD-NVML und Monitor/collector/UPSTREAM.md. Lizenztexte liegen auch im Paket unter /usr/share/doc/aphenaris-monitor.

## Bildnachweise · Artwork provenance

Aphenaris — © 2026 N. Jander. Die folgenden Motive außer dem Raumstationslogo wurden für das Projekt mit OpenAI ImageGen erstellt. Die Prüfsummen identifizieren die Projektdateien und die zugeordneten Vorlagen. Sie belegen keine ausschließlichen Rechte. Die Lizenzzuordnung in LICENSE gilt weiterhin, insbesondere die gesonderte Regel für das unveränderte Logo.

- Die fünf direkt übernommenen Hintergrund-Master, Observatorium und Weltraumhund stimmen mit den lokalen Generierungsausgaben überein. Das Raumstationslogo wurde als SVG gezeichnet und mit GdkPixbuf als transparentes PNG exportiert. Die statischen Bildschirmgrößen entstehen aus den Mastern über assets/wallpapers/Kollektion/render.sh.
- Deep Space wurde aus original.png und galaxy.png mit vergrößerter Galaxie zusammengesetzt. Das erneute Erzeugen mit dem archivierten Programm compose.c ergab denselben Master. Die beiden Ausgangsbilder und der Motivbogen sind interne Nachweise. Der Desktop liefert die fertigen Motive.
- Der Motivbogen mit neun Feldern enthält zeilenweise Kosmonaut, Alien, Rakete, Satellit, Astronautin, Marsmännchen, Weltraumkatze, Ringplanet und Roboter. Die Einzelmotive wurden für runde Benutzerbilder zugeschnitten und teilweise neu eingerahmt. Der Weltraumhund stammt aus einer eigenen Generierung.
- Die beiden Desktopaufnahmen unter Docs/screenshots entstanden in einer separaten GNOME-Sitzung. Fremde Elemente sind von der CC-Freigabe ausgenommen. Lokale App-Symbole und benutzerspezifische Symbolarchive werden nicht als Icon-Paket weitergegeben.

The table identifies the ImageGen assets, source images for the composite Deep Space wallpaper and the individual avatars by SHA-256. The avatar sheet was split and cropped for round portraits. The dog was generated separately. The space station logo is an original SVG with a PNG export and has separate terms. The license for original content does not cover third-party elements visible in screenshots.

| Datei / Asset | SHA-256 |
|---|---|
| Aurora.png | 4ecf7151a3aa12ebb35cc8fd5cdd47c4f855f822e7c7a4d790f9831cf7e0c766 |
| Deep-Space.png | ce0adef18d8587fe6b475da0f6935955121f4e1c27305f7ca6579bbdcddab0b3 |
| Eclipse.png | 3768be115d9c79580b41e42c8bfe12c4e3db33793724ba3b6d6f4f6a7a7b1dc5 |
| Nebula-V2.png | 574734462a135ce66cbbd0f41b719c6f20d07e2faf0555f4fe54559f4bf7955a |
| Orbital.png | 9aad85c3fa586e0c3b8fd7f93e1bea84885c4e3b8b9a23c3bf3bf93ea150f4e5 |
| Polarnacht.png | 2d7f1c6e4054fa8cd7c3b2783f48df0e0d5127433ca4bca23e3afabda4648543 |
| aphenaris.png | 388d059d546b773bc7d6ef637cce5262b96596eb044ebea0cbffe1edb8a19586 |
| observatory.png | c1d0c4e5cd79bd70b68dccaf284060a5b63a723c259335a2915bedfef5073d9e |
| Weltraumhund.png | 5dc589c28e84e1d696b30014d6ef3e3a178849f0d5c744653d62024361331658 |
| Deep Space / galaxy.png | 4718d41348e938c5a1b1aab415ca0918053704879617caae38bf58719ee2ef85 |
| Deep Space / original.png | 523588f066222413383c3a5d482f10db5bb2d1e5cdfea07501af0095072a28d4 |
| Avatar sheet / Motivbogen | 2053004237d2f61de940193d5a41253460bec70c37acca5a9ddf27faa967b8d9 |
| Alien.png | 07c91e14377d2980f94880dfce55806631b70b130ab3f4e96e728adc7d9d09d8 |
| Astronautin.png | 373c339042a824f68af69cd28602123514e44edc408f9d1151f64282e13b8668 |
| Kosmonaut.png | 8e27280fa2fcb40887cd438cf4fea65ee7ebffe44e5ea68b688d0ba473757f7a |
| Marsmaennchen.png | 26b7ed07bc4daf6c20a22bbafa58e1f1f346a17a68f58c8d874f3d7fb05b4836 |
| Rakete.png | 6194c87c3b719b19799070e82d2f039ba19a28f11580ef52e2796de44083183a |
| Ringplanet.png | 49ba2c8fa418e4ee7e03c311ba57ae99ba57ced587ffb9c3c4c1f0274ecedc0e |
| Roboter.png | 41ed400238c87042d330838a4a001680c23b81992c8fb00c9ea69925b3166f16 |
| Satellit.png | 84775acfaf25f0025a63d04c807e5d23ab53f894d2157ffbd0dd46260b5291d5 |
| Weltraumkatze.png | 2388cea680a28017dd48fed0d1e1c838810942577a5d16c6c5a512f98f4d46d2 |
