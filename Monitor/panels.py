# SPDX-License-Identifier: GPL-2.0-or-later
# © 2026 N. Jander
from pathlib import Path
from gi.repository import Gtk, Gio, GLib

def panel_settings():
    source=Gio.SettingsSchemaSource
    default=source.get_default()
    key='org.gnome.shell.extensions.aphenaris-control'
    for base in [GLib.get_user_data_dir(),*GLib.get_system_data_dirs()]:
        for suffix in ('gnome-shell/extensions/control@aphenaris.local/schemas','aphenaris-control/schemas'):
            path=Path(base)/suffix
            if (path/'gschemas.compiled').is_file():
                try:
                    schema=source.new_from_directory(str(path),default,False).lookup(key,False)
                    if schema and schema.has_key('panel-interval'):
                        return Gio.Settings.new_full(schema,None,None)
                except GLib.Error:
                    continue
    return None

class Panel(Gtk.Box):
    def __init__(self,columns):
        super().__init__(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        self.columns=columns
        self.heading=Gtk.Label(xalign=0,css_classes=['headline'])
        self.append(self.heading)
        self.grid=Gtk.Grid(column_homogeneous=True,column_spacing=10,row_spacing=10)
        self.append(Gtk.ScrolledWindow(child=self.grid,vexpand=True,hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.rows={}

    def update(self,title,items):
        self.heading.set_label(title)
        if list(self.rows)!=list(items):
            while self.grid.get_first_child():
                self.grid.remove(self.grid.get_first_child())
            self.rows.clear()
            for i,key in enumerate(items):
                card=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8,css_classes=['tile'])
                top=Gtk.Box(spacing=8)
                name=Gtk.Label(label=key,xalign=0,hexpand=True,ellipsize=3,tooltip_text=key)
                value=Gtk.Label(css_classes=['reading'])
                top.append(name)
                top.append(value)
                card.append(top)
                if self.columns==1:
                    secondary=Gtk.Label(xalign=0,css_classes=['upload'])
                else:
                    secondary=Gtk.ProgressBar(css_classes=['heat' if self.columns==2 else 'load'])
                if self.columns==1:
                    secondary.set_size_request(215,-1)
                    top.append(secondary)
                else:
                    card.append(secondary)
                self.grid.attach(card,i%self.columns,i//self.columns,1,1)
                self.rows[key]=(value,secondary)
        for key,(text,detail) in items.items():
            value,secondary=self.rows[key]
            value.set_label(text)
            if self.columns==1:
                secondary.set_label(detail)
            else:
                secondary.set_visible(detail is not None)
                secondary.set_fraction(min(1,max(0,(detail or 0)/100)))
