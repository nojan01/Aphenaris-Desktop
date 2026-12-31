# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import json
import stat
from pathlib import Path
from gi.repository import Gio, GLib, Gtk, Gdk, Pango, GObject

DEFAULT = {'size', 'time::modified'}
FIELDS = {
    'size': ('Größe', 10),
    'time::modified': ('Geändert', 19),
    'type': ('Typ', 17),
    'owner::user': ('Besitzer', 13),
    'owner::group': ('Gruppe', 13),
    'mode': ('Berechtigungen', 16),
    'octal': ('Oktal', 7),
    'time::created': ('Erstellt', 19),
    'time::access': ('Letzter Zugriff', 19),
    'time::changed': ('Metadaten geändert', 21),
    'standard::allocated-size': ('Belegter Speicher', 17),
    'unix::uid': ('UID', 7),
    'unix::gid': ('GID', 7),
    'unix::inode': ('Inode', 14),
    'standard::symlink-target': ('Linkziel', 24),
    'standard::content-type': ('MIME-Typ', 23),
}


def path():
    return Path(GLib.get_user_config_dir())/'aphenaris-voyager'/'columns.json'


ALL = ['name', *FIELDS]


def load():
    try:
        values = json.loads(path().read_text())
    except (OSError, ValueError):
        values = {}
    if isinstance(values, list):  # 0.3.1
        values = {'visible': values}
    if not isinstance(values, dict):
        values = {}
    keys = values.get('visible')
    if not isinstance(keys, list) or not all(isinstance(k, str) and k in FIELDS for k in keys):
        keys = DEFAULT
    order = values.get('order')
    if not isinstance(order, list) or not all(isinstance(k, str) for k in order):
        order = []
    order = list(dict.fromkeys(k for k in order + ALL if k in ALL))
    widths = values.get('widths')
    if not isinstance(widths, dict):
        widths = {}
    return set(keys), order, {k:w for k,w in widths.items()
                              if k in ALL and type(w) is int and 60 <= w <= 2400}


class Width(GObject.Object):
    pixels = GObject.Property(type=int, default=100)
    expand = GObject.Property(type=bool, default=False)


class Layout:
    def __init__(self):
        self.visible, self.order, self.widths = load()
        self.sizes = {}
        for key in ALL:
            initial = 150 if key == 'name' else FIELDS[key][1]*9
            self.sizes[key] = Width(pixels=self.widths.get(key, initial),
                                    expand=key=='name' and key not in self.widths)

    def bind(self, key, widget):
        size = self.sizes[key]
        size.bind_property('pixels', widget, 'width-request', GObject.BindingFlags.SYNC_CREATE)
        size.bind_property('expand', widget, 'hexpand', GObject.BindingFlags.SYNC_CREATE)

    def resize(self, key, width):
        width = max(90 if key=='name' else 60, min(2400, round(width)))
        self.widths[key] = width
        self.sizes[key].expand = False
        self.sizes[key].pixels = width

    def save(self):
        file = path()
        file.parent.mkdir(parents=True, exist_ok=True)
        data = dict(visible=sorted(self.visible), order=self.order, widths=self.widths)
        GLib.file_set_contents(str(file), json.dumps(data).encode())


def value(info, key):
    if key in ('mode', 'octal'):
        if not info.has_attribute('unix::mode'):
            return '—'
        mode = info.get_attribute_uint32('unix::mode')
        return stat.filemode(mode) if key == 'mode' else f'{stat.S_IMODE(mode):04o}'
    if key == 'type':
        mime = info.get_content_type()
        return Gio.content_type_get_description(mime) if mime else '—'
    if not info.has_attribute(key):
        return '—'
    if key.startswith('time::'):
        date = GLib.DateTime.new_from_unix_local(info.get_attribute_uint64(key))
        return date.format('%x %H:%M') if date else '—'
    if key == 'standard::allocated-size':
        return GLib.format_size(info.get_attribute_uint64(key))
    return info.get_attribute_as_string(key) or '—'


def cell(key, title=''):
    return Gtk.Label(label=title, max_width_chars=1, ellipsize=Pango.EllipsizeMode.END,
                     xalign=1 if key=='size' else 0)


class Header(Gtk.ScrolledWindow):
    def __init__(self, win, tr, sort_by):
        self.sort_by = sort_by
        self.current_sort = ('name', False)
        super().__init__(hscrollbar_policy=Gtk.PolicyType.EXTERNAL,
                         vscrollbar_policy=Gtk.PolicyType.NEVER)
        self.win, self.tr = win, tr
        self.line = Gtk.Box(spacing=10, css_classes=['columns'])
        self.set_child(self.line)
        self.menu = Gtk.Popover()
        self.menu.set_parent(self)
        options = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.menu.set_child(options)
        options.append(Gtk.Label(label=tr('Spalten auswählen'), css_classes=['heading']))
        options.append(Gtk.CheckButton(label=tr('Name'), active=True, sensitive=False))
        fields = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        options.append(Gtk.ScrolledWindow(child=fields, min_content_width=225, min_content_height=300,
                                          hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.buttons = {}
        for key, (title, width) in FIELDS.items():
            check = Gtk.CheckButton(label=tr(title))
            self.buttons[key] = check
            check.connect('toggled', self.changed, key)
            fields.append(check)
        reset = Gtk.Button(label=tr('Standard wiederherstellen'))
        reset.connect('clicked', self.reset)
        options.append(reset)
        self.click = Gtk.GestureClick(button=3)
        self.click.connect('pressed', self.open_menu)
        self.add_controller(self.click)
        self.set_tooltip_text(tr('Rechtsklick für Spaltenauswahl'))
        self.drag = Gtk.GestureDrag(button=1, propagation_phase=Gtk.PropagationPhase.CAPTURE)
        self.drag.connect('drag-begin', self.begin)
        self.drag.connect('drag-update', self.update)
        self.drag.connect('drag-end', self.end)
        self.line.add_controller(self.drag)
        self.refresh()

    def open_menu(self, gesture, n, x, y):
        point = Gdk.Rectangle()
        point.x, point.y, point.width, point.height = int(x), int(y), 1, 1
        self.menu.set_pointing_to(point)
        self.menu.popup()

    def changed(self, check, key):
        if check.get_active() != (key in self.win.visible_fields):
            self.win.set_columns(self.win.visible_fields ^ {key})

    def reset(self, *_):
        layout = self.win.column_layout
        layout.order = ALL.copy()
        layout.widths.clear()
        for key, size in layout.sizes.items():
            size.expand = key == 'name'
            size.pixels = 150 if key == 'name' else FIELDS[key][1]*9
        self.win.set_columns(DEFAULT.copy())

    def refresh(self):
        while self.line.get_first_child():
            self.line.remove(self.line.get_first_child())
        for key, check in self.buttons.items():
            check.set_active(key in self.win.visible_fields)
        self.headings = {}
        layout = self.win.column_layout
        for key in layout.order:
            if key != 'name' and key not in self.win.visible_fields:
                continue
            title = self.tr('Name') if key == 'name' else self.tr(FIELDS[key][0])
            group = Gtk.Box()
            layout.bind(key, group)
            label = cell(key, title)
            label.set_hexpand(True)
            label.set_cursor_from_name('pointer')
            group.arrow = Gtk.Label(css_classes=['accent'])
            grip = Gtk.Box(width_request=9, css_classes=['grip'])
            grip.set_cursor_from_name('col-resize')
            group.append(label)
            group.append(group.arrow)
            group.append(grip)
            self.line.append(group)
            self.headings[key] = group

        self.indicate(*self.current_sort)

    def indicate(self, key, descending):
        self.current_sort = key, descending
        for field, group in self.headings.items():
            group.arrow.set_text((' ▾' if descending else ' ▴') if field == key else '')

    def begin(self, gesture, x, y):
        self.moved = False
        self.dragging = None
        for key, group in self.headings.items():
            left = group.translate_coordinates(self.line, 0, 0)[-2]
            width = group.get_width()
            if left <= x <= left+width:
                self.dragging = (key, width, x, x >= left+width-9)
                self.target = key
                break

    def update(self, gesture, dx, dy):
        if not self.dragging:
            return
        key, width, origin, resize = self.dragging
        self.moved |= max(abs(dx), abs(dy)) >= 5
        if resize:
            self.win.column_layout.resize(key, width+dx)
            return
        self.target = next(reversed(self.headings))
        for k, group in self.headings.items():
            left = group.translate_coordinates(self.line, 0, 0)[-2]
            if origin + dx < left + group.get_width() + 5:
                self.target = k
                break
        for k, group in self.headings.items():
            (group.add_css_class if k == self.target else group.remove_css_class)('drop-column')

    def end(self, gesture, dx, dy):
        if not self.dragging:
            return
        key, width, origin, resize = self.dragging
        self.dragging = None
        for group in self.headings.values():
            group.remove_css_class('drop-column')
        if resize:
            if dx:
                self.win.column_layout.resize(key, width+dx)
                self.win.save_columns()
        elif not self.moved and max(abs(dx), abs(dy)) < 5:
            self.sort_by(key)
        elif key != self.target and abs(dx) >= 5:
            order = self.win.column_layout.order
            pos = order.index(self.target)
            order.remove(key)
            order.insert(pos, key)
            self.win.set_columns(self.win.visible_fields)
