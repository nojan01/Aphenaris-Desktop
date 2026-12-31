# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
from pathlib import Path
from gi.repository import Gio, GLib, Gtk, Gdk, Pango
from preview import render

FOLDER = Gio.FileIcon.new(Gio.File.new_for_path(str(Path(__file__).resolve().with_name('folder.svg'))))


def icon_for(info):
    if info.get_file_type() == Gio.FileType.DIRECTORY:
        return FOLDER
    return info.get_symbolic_icon() or Gio.ThemedIcon.new('text-x-generic-symbolic')


def capacity(file, callback):
    if not file.is_native():
        return
    def ready(source, result):
        try:
            info = source.query_filesystem_info_finish(result)
        except GLib.Error:
            return
        total = info.get_attribute_uint64('filesystem::size')
        if total and info.has_attribute('filesystem::free'):
            callback(info.get_attribute_uint64('filesystem::free'), total)
    file.query_filesystem_info_async('filesystem::free,filesystem::size', GLib.PRIORITY_LOW, None, ready)


def resize_image(tile, percent):
    tile.frame.set_size_request(round(205 * percent / 100), round(135 * percent / 100))
    tile.frame.set_halign(Gtk.Align.CENTER)
    tile.name.set_max_width_chars(max(10, round(21 * percent / 100)))


def setup_tile(factory, item):
    tile = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
    tile.file_row = True
    tile.job = None
    tile.icon = Gtk.Image(pixel_size=68, css_classes=["accent"])
    tile.pic = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
    tile.frame = Gtk.Stack(height_request=72, valign=Gtk.Align.END, width_request=88, overflow=Gtk.Overflow.HIDDEN)
    tile.frame.add_css_class('framepic')
    tile.frame.add_child(tile.icon)
    tile.photo = Gtk.Overlay()
    tile.photo.add_overlay(tile.pic)
    tile.frame.add_child(tile.photo)
    tile.name = Gtk.Label(wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, lines=2,
                          ellipsize=Pango.EllipsizeMode.MIDDLE, justify=Gtk.Justification.CENTER,
                          max_width_chars=10, halign=Gtk.Align.CENTER)
    tile.append(tile.frame)
    tile.append(tile.name)
    item.set_child(tile)


def release_tile(factory, item):
    tile = item.get_child()
    job, tile.job = tile.job, None
    if job:
        job.cancel()
    if hasattr(tile, 'images'):
        tile.images.discard(tile)
    tile.name.set_max_width_chars(10)
    tile.frame.set_halign(Gtk.Align.FILL)
    tile.pic.set_paintable(None)
    tile.frame.set_visible_child(tile.icon)
    tile.frame.set_size_request(88, 72)


def display(tile, job):
    if job is not tile.job:
        return False
    tile.job = None
    if not job.cancelled() and not job.exception():
        pix = job.result()
        if pix is not None:
            tile.pic.set_paintable(Gdk.Texture.new_for_pixbuf(pix))
            tile.frame.set_visible_child(tile.photo)
            return False
    tile.images.discard(tile)
    tile.frame.set_size_request(88, 72)
    tile.name.set_max_width_chars(10)
    return False


def bind_tile(factory, item, page):
    tile = item.get_child()
    info = tile.current = item.get_item()
    tile.set_tooltip_text(info.get_display_name())
    tile.name.set_text(info.get_display_name())
    page.win.marks.bind(tile.icon, page, info)
    mime = info.get_content_type() or ''
    if (page.place and page.place.is_native() and not info.get_is_symlink()
            and info.get_file_type() == Gio.FileType.REGULAR and mime.startswith('image/')):
        tile.images = page.win.image_tiles
        tile.images.add(tile)
        resize_image(tile, page.win.zoom.get_value())
        path = page.file_for(info).get_path()
        tile.job = page.win.thumbs.submit(render, path, mime, 440)
        tile.job.add_done_callback(lambda job: GLib.idle_add(display, tile, job))


def gallery(page):
    factory = Gtk.SignalListItemFactory()
    factory.connect('setup', setup_tile)
    factory.connect('bind', bind_tile, page)
    factory.connect('unbind', release_tile)
    return Gtk.GridView(factory=factory, min_columns=1, max_columns=32)
