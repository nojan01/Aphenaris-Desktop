# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import json
import weakref
from pathlib import Path
from gi.repository import Gio, GLib
import columns
import panels

COLORS = {
    'Rot': ('#ff9885','#ff526e','#b51a64'),
    'Orange': ('#ffdc87','#ff993d','#e35522'),
    'Gelb': ('#fff9ac','#ffdf40','#ed9d09'),
    'Grün': ('#a1ffd1','#30da98','#008e83'),
    'Blau': ('#86eeff','#269aff','#4841da'),
    'Violett': ('#edb0ff','#b573ff','#7333d3'),
}
SVG = Path(__file__).with_name('folder.svg').read_text()
ICONS = {key: Gio.BytesIcon.new(GLib.Bytes.new(
    SVG.replace('#00ffef', a).replace('#32caff', b).replace('#944aff', c).encode()))
    for key, (a,b,c) in COLORS.items()}


class Bookmarks:
    def __init__(self):
        self.path = columns.path().with_name('folders.json')
        self.images = weakref.WeakKeyDictionary()
        self.favorites = []
        self.colors = {}
        try:
            data = json.loads(self.path.read_text())
            self.favorites = list(dict.fromkeys(p for p in data['favorites'] if Path(p).is_absolute()))
            self.colors = {p:c for p,c in data['colors'].items() if Path(p).is_absolute() and c in COLORS}
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            pass

    def bind(self, image, page, info):
        self.images.pop(image, None)
        if info.get_file_type() == Gio.FileType.DIRECTORY and page.place:
            path = page.file_for(info).get_path()
            if path:
                self.images[image] = path
                image.set_from_gicon(ICONS.get(self.colors.get(path), panels.FOLDER))
                return
        image.set_from_gicon(panels.icon_for(info))

    def save(self, owner, favorites, colors):
        if favorites == self.favorites and colors == self.colors:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            data = json.dumps(dict(favorites=favorites, colors=colors)).encode()
            GLib.file_set_contents(str(self.path), data)
        except (GLib.Error, OSError) as exc:
            owner.message(str(exc))
            return
        self.favorites, self.colors = favorites, colors
        for image, path in list(self.images.items()):
            image.set_from_gicon(ICONS.get(colors.get(path), panels.FOLDER))
        owner.sidebar()
        owner.mark_place()

    def toggle(self, owner, path):
        favorites = self.favorites.copy()
        if path in favorites:
            favorites.remove(path)
        else:
            favorites.append(path)
        self.save(owner, favorites, self.colors)

    def color(self, owner, path, key):
        colors = self.colors.copy()
        if key:
            colors[path] = key
        else:
            colors.pop(path, None)
        self.save(owner, self.favorites, colors)

    def moved(self, owner, pairs):
        mapping = dict(pairs)
        def resolve(path):
            original = Path(path)
            for parent in (original, *original.parents):
                if parent in mapping:
                    return str(mapping[parent] / original.relative_to(parent))
            return path
        self.save(owner, list(dict.fromkeys(map(resolve, self.favorites))),
                  {resolve(p):c for p,c in self.colors.items()})
