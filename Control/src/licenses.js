// SPDX-License-Identifier: GPL-2.0-or-later
// © 2026 N. Jander
import Adw from 'gi://Adw';
import Gtk from 'gi://Gtk';
import Gio from 'gi://Gio';
import {tr} from './velText.js';

const dir = Gio.File.new_for_uri(import.meta.url).get_parent().get_child('notices');
const local = name => dir.get_child(name);
const copyright = pkg => Gio.File.new_for_path('/usr/share/doc/' + pkg + '/copyright');

function read(file) {
    try {
        return new TextDecoder().decode(file.load_contents(null)[1]).trim();
    } catch (error) {
        return tr('Hinweise auf diesem System nicht verfügbar.') + '\n' + file.get_path();
    }
}

function showText(window, title, files) {
    const dialog = new Adw.Dialog({title, content_width: 760, content_height: 620});
    const body = new Gtk.Box({orientation: Gtk.Orientation.VERTICAL});
    body.append(new Adw.HeaderBar());
    const view = new Gtk.TextView({editable: false, wrap_mode: Gtk.WrapMode.WORD_CHAR,
        left_margin: 22, right_margin: 22, top_margin: 16, bottom_margin: 22});
    const buffer = view.buffer;
    const docs = new Map();
    for (const file of files) {
        const text = read(file);
        const label = file.get_basename() === 'copyright' ? file.get_parent().get_basename() : file.get_basename();
        docs.set(text, [...(docs.get(text) ?? []), label]);
    }
    buffer.text = Array.from(docs, ([text, labels]) =>
        (files.length > 1 ? labels.join(' · ') + '\n\n' : '') + text).join('\n\n────────────────────────\n\n');
    const search = new Gtk.SearchEntry({placeholder_text: tr('Im Lizenztext suchen'),
        margin_start: 16, margin_end: 16, margin_bottom: 8});
    const find = next => {
        const start = buffer.get_start_iter();
        const from = next ? buffer.get_iter_at_mark(buffer.get_insert()) : start;
        if (search.text) {
            for (const pos of [from, start]) {
                const [found, a, b] = pos.forward_search(search.text, Gtk.TextSearchFlags.CASE_INSENSITIVE, null);
                if (found) {
                    buffer.select_range(b, a);
                    view.scroll_to_iter(a, 0.1, true, 0, 0.25);
                    search.remove_css_class('error');
                    return;
                }
            }
        }
        buffer.place_cursor(start);
        if (search.text) search.add_css_class('error');
        else search.remove_css_class('error');
    };
    search.connect('search-changed', () => find(false));
    search.connect('activate', () => find(true));
    body.append(search);
    body.append(new Gtk.ScrolledWindow({vexpand: true, child: view}));
    dialog.child = body;
    dialog.present(window);
}

// Direct Debian dependencies, optional integrations and tools used by the build.
// Debian copyright files include exceptions, per-file terms and additional licences.
const packages = [
    ['GNOME Shell · gnome-extensions', 'GPL-2.0-or-later', 'gnome-shell'],
    ['GNOME Display Manager', 'GPL-2.0-or-later', 'gdm3'],
    ['GJS', 'MIT / LGPL-2.0-or-later', 'gjs'],
    ['GTK 4 · libadwaita', 'LGPL-2.1-or-later', 'libgtk-4-1 libadwaita-1-0'],
    ['GTK 3', 'LGPL-2.0+ · LGPL-2.1+ · MIT', 'libgtk-3-0t64'],
    ['GLib · GIO · GSettings', 'LGPL-2.1-or-later', 'libglib2.0-0t64 libglib2.0-bin'],
    ['dconf', 'LGPL-2.0-or-later', 'dconf-cli dconf-gsettings-backend'],
    ['Python 3', 'PSF-2.0', 'python3.13 python3'],
    ['PyGObject', 'LGPL-2.1-or-later', 'python3-gi'],
    ['Qt 6 · Core, GUI, Widgets, Network, Wayland', 'LGPL-3.0 / GPL · Qt', 'libqt6core6t64 libqt6gui6 libqt6widgets6 libqt6network6 qt6-qpa-plugins qt6-wayland'],
    ['Cairo', 'LGPL-2.1 / MPL-1.1', 'libcairo2'],
    ['Pango', 'LGPL-2.0+ · LGPL-2.1+', 'libpango-1.0-0'],
    ['GdkPixbuf', 'LGPL-2.0+ · LGPL-2.1+ · CC0-1.0', 'libgdk-pixbuf-2.0-0'],
    ['libpng', 'libpng', 'libpng-dev libpng16-16t64'],
    ['FFmpeg', 'LGPL-2.1+ · GPL', 'ffmpeg'],
    ['PipeWire', 'MIT · LGPL-2.1+', 'pipewire-bin'],
    ['PulseAudio', 'LGPL-2.1+ · GPL', 'pulseaudio-utils libpulse0'],
    ['ALSA Utilities', 'GPL-2.0', 'alsa-utils'],
    ['libsndfile · mpg123', 'LGPL-2.1 / LGPL-2.1+', 'libsndfile1 libmpg123-0t64 libmpg123-0'],
    ['GVfs', 'LGPL-2.0-or-later', 'gvfs gvfs-backends gvfs-daemons'],
    ['UDisks', 'GPL-2.0-or-later', 'udisks2'],
    ['7-Zip · Debian', 'LGPL-2.1+ · Debian copyright', '7zip'],
    ['Bubblewrap', 'LGPL-2.0+ · LGPL-2.1+', 'bubblewrap'],
    ['dpkg-repack', 'GPL · Debian copyright', 'dpkg-repack'],
    ['GNU tar · gzip · XZ · bzip2', 'GPL · 0BSD · bzip2', 'tar gzip xz-utils bzip2'],
    ['Poppler · pdftoppm', 'GPL-2.0 / GPL-3.0', 'poppler-utils'],
    ['Nautilus · GNOME Terminal · GNOME Text Editor', 'GPL-3.0-or-later', 'nautilus gnome-terminal gnome-text-editor'],
    ['Zenity', 'LGPL-2.0-or-later', 'zenity'],
    ['GNU GRUB', 'GPL-3.0-or-later', 'grub-common grub2-common'],
    ['Plymouth', 'GPL-2.0-or-later', 'plymouth plymouth-label'],
    ['initramfs-tools', 'GPL-2.0-or-later', 'initramfs-tools'],
    ['systemd · udev · journalctl · busctl', 'LGPL-2.1-or-later', 'systemd udev'],
    ['util-linux', 'GPL-2.0+ · LGPL · BSD', 'util-linux'],
    ['Polkit · pkexec', 'LGPL-2.0+ · MIT', 'pkexec policykit-1'],
    ['APT · dpkg', 'GPL-2.0-or-later', 'apt dpkg'],
    ['OpenSSL', 'Apache-2.0', 'openssl'],
    ['CA Certificates', 'GPL-2.0+ · MPL', 'ca-certificates'],
    ['GitHub CLI', 'MIT', 'gh'],
    ['GNU Bash · Coreutils · gettext', 'GPL-3.0-or-later', 'bash coreutils gettext'],
    ['GCC · libgcc · libstdc++', 'GPL-3.0+ · GCC Runtime Library Exception', 'gcc-14 libgcc-s1 libstdc++6'],
    ['glibc', 'LGPL-2.1-or-later', 'libc6 libc6-dev'],
    ['D-Bus', 'GPL-2.0+ / AFL-2.1 · MIT', 'dbus'],
    ['Flatpak', 'LGPL-2.0+ · LGPL-2.1+', 'flatpak'],
    ['GObject Introspection', 'LGPL-2.1-or-later', 'libgirepository-2.0-0 gir1.2-glib-2.0'],
    ['desktop-file-utils', 'GPL-2.0-or-later', 'desktop-file-utils'],
    ['GNU Make · sed · grep · findutils', 'GPL-3.0-or-later', 'make sed grep findutils'],
    ['pkgconf', 'ISC', 'pkgconf'],
    ['CMake · CPack', 'BSD-3-Clause', 'cmake'],
];

export function addLicenses(page, window) {
    function section(title, description = '') {
        const group = new Adw.PreferencesGroup({title, description});
        page.add(group);
        return group;
    }
    function entry(group, title, subtitle, files) {
        const row = new Adw.ActionRow({title, subtitle, activatable: true, use_markup: false});
        row.add_suffix(new Gtk.Image({icon_name: 'go-next-symbolic', css_classes: ['dim-label']}));
        row.connect('activated', () => showText(window, title, files));
        if (group instanceof Adw.ExpanderRow) group.add_row(row);
        else group.add(row);
    }
    const own = section('Aphenaris Desktop', tr('Ein Eintrag öffnet die zugehörigen Lizenztexte und Rechtehinweise.'));
    const gpl = [local('Aphenaris'), local('GPL-2')];
    entry(own, 'Control · Aurora Dock · Orbit · Voyager · App-Manager', 'GPL-2.0-or-later', gpl);
    entry(own, tr('Aphenaris Systemmonitor'), 'GPL-2.0-or-later · MIT', [...gpl, local('MIT-Hardwaretest')]);
    entry(own, tr('Installer, Updates und Kernelstartprotokoll'), 'GPL-2.0-or-later', gpl);
    entry(own, tr('Boot- und Anmeldedesign, Icon-Generator, Animationen und Sternenflug'), 'GPL-2.0-or-later · ' + tr('Programmcode'), gpl);
    entry(own, 'Aphenaris Pulsar · WeckPilot Qt6', 'MIT', [local('MIT-Pulsar')]);
    entry(own, tr('Handbuch, Hintergrundbilder, Avatare, Mauszeiger und Raumschiff'), 'CC BY 4.0', [local('CC-BY-4.0'), local('Aphenaris')]);
    entry(own, tr('Aphenaris-Logo'), 'LicenseRef-Aphenaris-Logo', [local('Aphenaris')]);
    entry(own, tr('AppStream-Metadaten'), 'CC0-1.0', [local('CC0-1.0')]);

    const changed = section(tr('Übernommene und angepasste Komponenten'));
    entry(changed, 'btop++ 1.4.8 · TMFMC', 'Apache-2.0 · Aristocratos · N. Jander', [local('TMFMC-NOTICE'),local('Apache-2.0')]);
    entry(changed, 'GPUTaskman 0.9.0', 'MIT · Scott Hanselman', [local('MIT-GPUTaskman')]);
    entry(changed, 'NVIDIA nvidia-ml-py 13.615.71', 'BSD-3-Clause · NVIDIA', [local('BSD-NVML')]);
    entry(changed, 'Dash to Dock 100-2', 'GPL-2.0-or-later · ' + tr('Dock, Einstellungen und Übersetzungen'),
        [local('Dash-to-Dock'), local('Dash-to-Dock-copyright'), local('GPL-2')]);
    entry(changed, 'desktopIconsIntegration.js', 'BSD-1-Clause · Sergio Costas', [local('BSD-1-Clause')]);
    entry(changed, 'Desktop Icons NG (DING)', 'GPL-3.0-only · ' + tr('Optionaler Patch für Dateiübertragungen'),
        [local('DING'), local('GPL-3')]);
    entry(changed, 'Ubuntu Process Manager 0.2.1', 'MIT · ' + tr('Prozessgruppierung im App-Manager'), [local('MIT-Process-Manager')]);

    const system = section(tr('Systemprogramme und Bibliotheken'),
        tr('Direkt verwendete Debian-Pakete, optionale Programme und Bauwerkzeuge. Die Übersicht nennt Hauptlizenzen. Für einzelne Dateien gelten die jeweiligen Paketangaben.'));
    const list = new Adw.ExpanderRow({title: tr('Debian-Komponenten'), subtitle: tr('Lizenzangaben und lokale Originalhinweise')});
    system.add(list);
    for (const [title, license, ids] of packages) {
        const docs = ids.split(' ').map(copyright);
        const installed = docs.filter(f => f.query_exists(null));
        entry(list, title, license, installed.length ? installed : ids === 'cmake' ? [local('CMake')] : docs);
    }
    const texts = new Adw.ExpanderRow({title: tr('Lizenztexte im Original')});
    system.add(texts);
    for (const name of ['GPL-2','GPL-3','LGPL-2','LGPL-2.1','LGPL-3','Apache-2.0','MPL-1.1','CC0-1.0','CC-BY-4.0','BSD-1-Clause','MIT-Pulsar','MIT-Process-Manager','MIT-Hardwaretest','MIT-GPUTaskman','BSD-NVML'])
        entry(texts, name, '', [local(name)]);
    section('').add(new Gtk.Label({label: '© 2026 N. Jander', css_classes: ['caption','dim-label'],
        margin_top: 16, margin_bottom: 10, selectable: true}));
}
