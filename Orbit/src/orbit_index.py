# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import json
from pathlib import Path
from gi.repository import Gio, GLib

def index(config, data):
    rows = {}
    def add(kind, uri, label=''):
        if not uri.startswith('file:///'):
            return
        file = Gio.File.new_for_uri(uri)
        if file.get_path():
            rows[kind,uri] = (kind, label or file.get_basename() or '/', uri)
    try:
        for path in json.loads((config/'aphenaris-voyager/folders.json').read_text())['favorites']:
            if isinstance(path,str) and path.startswith('/'):
                add('@',Gio.File.new_for_path(path).get_uri())
    except (OSError,ValueError,TypeError,KeyError):
        pass
    for version in ('gtk-3.0','gtk-4.0'):
        try:
            for line in (config/version/'bookmarks').read_text().splitlines():
                uri, _, title=line.partition(' ')
                add('@',uri,title)
        except (OSError,ValueError):
            pass
    if Gio.Settings.new('org.gnome.desktop.privacy').get_boolean('remember-recent-files'):
        try:
            recent=GLib.BookmarkFile()
            recent.load_from_file(str(data/'recently-used.xbel'))
            for uri in sorted(recent.get_uris(), key=lambda u:recent.get_modified_date_time(u).to_unix(), reverse=True)[:150]:
                if not recent.get_is_private(uri):
                    add('~',uri)
        except (GLib.Error,ValueError):
            pass
    return list(rows.values())

if __name__=='__main__':
    print(json.dumps(index(Path(GLib.get_user_config_dir()),Path(GLib.get_user_data_dir()))))
