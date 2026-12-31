# Translating Aphenaris · Aphenaris übersetzen

## Personal language files · Eigene Sprachdateien

Use [Aphenaris.json](templates/Aphenaris.json) for the current source build, including Voyager, Pulsar and System Monitor. For the installed **0.6.16** release use [Aphenaris-0.6.16.json](templates/Aphenaris-0.6.16.json). Control → Desktop → Language also exports the matching template. Fill in at least one value on the right before importing. Keep placeholders such as `%1` unchanged.

Für den aktuellen Quellstand einschließlich Voyager, Pulsar und Systemmonitor gilt [Aphenaris.json](templates/Aphenaris.json). Für die installierte Version **0.6.16** bitte [Aphenaris-0.6.16.json](templates/Aphenaris-0.6.16.json) verwenden. Unter Control → Desktop → Sprache lässt sich die passende Vorlage auch direkt speichern. Vor dem Import mindestens einen Wert rechts übersetzen. Platzhalter wie `%1` beibehalten.

## Bundled desktop catalog · Mitgelieferter Desktop-Katalog

[blank.json](templates/blank.json) covers only the shared desktop catalog. Diese Vorlage enthält nur den gemeinsamen Desktop-Katalog.

No programming is required. Copy en.json to a new UTF-8 file such as fr.json, it.json or pt_BR.json. The file name determines the language. Keep the German keys on the left unchanged. Translate only the text on the right. You can start with the empty template in templates/blank.json. Use an empty string for unfinished translations. Do not copy English text over a translation you have not checked.

Für eine neue Sprache eine Kopie von en.json direkt in i18n ablegen, etwa fr.json oder pl.json. Nur die Werte rechts übersetzen. Die deutschen Schlüssel links unverändert lassen. Alternativ die leere Vorlage templates/blank.json verwenden. Unfertige Einträge dürfen leer bleiben. Dann erscheint der englische Text.

- Preserve spaces, line breaks, symbols such as +, * and #, and placeholders like {old}, {version}, {shown} and {total}. You can change their order. Save as UTF-8 without comments or trailing commas.
- Run `python3 i18n/check.py` from the project root. It checks JSON syntax, unknown and duplicate keys, placeholders and completeness. The maintainer rebuilds the package with `bash Installer/build.sh`. Translation files are included automatically.
- A maintainer can test the result with `LANGUAGE=fr LC_ALL=C.UTF-8 python3 Installer/aphenaris-install.py` after adding fr.json. Sign out and back in after a desktop update. The session preference determines the language. English is the fallback for unfinished strings.
- The manual is separate. Copy Docs/guide.en to Docs/guide.fr and translate the headings and paragraphs. Keep the same headings count and order, the # markers, the three sample prefixes and the separator “ — ”. The next documentation build includes the language automatically. Launcher metadata uses Name[fr] and Comment[fr] in .desktop templates. GRUB and the native messages of third-party tools are separate.
- Please state the name you wish to be credited under and the terms on which you contribute. Only submit translations you are allowed to share. Do not include personal data or passwords.
Control → Desktop → Language saves a UTF-8 JSON template with German keys. Import one flat JSON object, maximum 1 MiB. Duplicate or unknown keys and mismatched placeholders are rejected. Blank translations fall back to English. The active selection and the last imported translation are stored in $XDG_CONFIG_HOME/aphenaris/language.json.

## Build

Control builds and source exports regenerate the templates. Run `python3 i18n/check.py --update` to refresh them manually and `python3 i18n/check.py` to detect stale files. Literal translation calls are checked automatically. Review dynamic labels and unmarked text manually.

Control-Build und Quelltextexport erzeugen die Vorlagen automatisch. Zum manuellen Aktualisieren dient `python3 i18n/check.py --update`, zum Prüfen `python3 i18n/check.py`. Dynamisch gebildete und unmarkierte Texte müssen zusätzlich von Hand geprüft werden.
