# SPDX-License-Identifier: GPL-2.0-or-later
import time, tempfile
import voyager as v
from voyager import Gtk, Gio, GLib, Path

def wait(condition):
    limit = time.monotonic()+7
    while not condition():
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)
        assert time.monotonic()<limit, 'timeout'

def settle(tab):
    wait(lambda: not tab.pending)
    assert tab.place, tab.status.get_text()

app = Gtk.Application(application_id='local.aphenaris.Voyager.Test',flags=Gio.ApplicationFlags.NON_UNIQUE)
app.register()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    src, dst = root/'A #1', root/'B'
    src.mkdir()
    dst.mkdir()
    (src/'test.txt').write_text('Voyager')
    (src/'.hidden').touch()
    v.columns.path = lambda: root/'settings'/'columns.json'
    v.columns.path().parent.mkdir()
    v.columns.path().write_text('["size", "time::modified"]')
    v.HOME = Gio.File.new_for_path(str(src))
    assert v.local(v.elevated(v.HOME)).equal(v.HOME)
    v.start(app)
    w = app.get_active_window()
    for trigger in (lambda: w.help_button.emit('clicked'), lambda: w.key(None,v.Gdk.KEY_F1,0,0)):
        trigger()
        help_window=next(d for d in Gtk.Window.list_toplevels() if isinstance(d,Gtk.Dialog) and d.get_transient_for()==w)
        assert help_window.get_title()==v._('Tastenkombinationen')
        help_window.response(Gtk.ResponseType.CLOSE)
    print('F1 OK')
    about = w.about()
    assert about.get_license_type() == Gtk.License.GPL_2_0
    about.destroy()
    a,b = w.tab(), w.tab(w.books[1])
    settle(a)
    settle(b)
    def archive_action(name, label):
        pos = next(i for i in range(a.selection.get_n_items())
                   if a.selection.get_item(i).get_name() == name)
        a.selection.select_item(pos, True)
        a.file_menu(10, 10, True)
        next(btn for btn in a.popup.get_child() if isinstance(btn, Gtk.Button)
             and btn.get_tooltip_text() == v._(label)).emit('clicked')

    def checksum_dialog():
        dialog = next(d for d in Gtk.Window.list_toplevels()
                      if d.get_transient_for()==w and d.get_title()==v._('Prüfsummen'))
        children = list(dialog.get_child())
        wait(lambda: not children[-3].get_visible())
        return dialog, children
    archive_action('test.txt', 'Prüfsummen')
    dialog, controls = checksum_dialog()
    expected = controls[-4]
    import hashlib
    expected.set_text(hashlib.sha512(b'Voyager').hexdigest().upper())
    assert controls[0].get_selected()==1 and controls[-2].has_css_class('success')
    expected.set_text('0'*64)
    assert controls[0].get_selected()==0 and controls[-2].has_css_class('error')
    expected.set_text('123')
    assert controls[-2].get_text()==v._('Ungültige Prüfsumme für das gewählte Verfahren.')
    dialog.close()
    for content, result in [('Voyager', 'success'), ('voyager', 'error')]:
        (src/'second.txt').write_text(content)
        a.refresh()
        settle(a)
        a.selection.select_all()
        a.file_menu(10,10,True)
        next(btn for btn in a.popup.get_child() if isinstance(btn,Gtk.Button)
             and btn.get_tooltip_text()==v._('Prüfsummen')).emit('clicked')
        dialog, controls = checksum_dialog()
        assert controls[-2].has_css_class(result)
        dialog.close()
    (src/'second.txt').unlink()
    a.refresh()
    settle(a)
    print('Checksum dialog OK')
    archive_action('test.txt', 'Komprimieren …')
    dialog = next(d for d in Gtk.Window.list_toplevels()
                  if isinstance(d, Gtk.Dialog) and d.get_transient_for() == w)
    next(c for c in dialog.get_content_area() if isinstance(c, Gtk.Entry)).set_text('Archiv')
    dialog.response(Gtk.ResponseType.OK)
    wait(lambda: not w.busy)
    settle(a)
    assert (src/'Archiv.zip').is_file()
    archive_action('Archiv.zip', 'Hier entpacken')
    wait(lambda: not w.busy)
    settle(a)
    assert (src/'Archiv'/'test.txt').read_text() == 'Voyager'
    (src/'Archiv'/'test.txt').unlink()
    (src/'Archiv').rmdir()
    (src/'Archiv.zip').unlink()
    a.refresh()
    settle(a)
    settle(b)
    print('Archive menu OK')
    def archive_dialog():
        return next(d for d in Gtk.Window.list_toplevels()
                    if isinstance(d, Gtk.Dialog) and d.get_transient_for() == w)
    archive_action('test.txt', 'Komprimieren …')
    dialog = archive_dialog()
    widgets = list(dialog.get_content_area())
    next(c for c in widgets if isinstance(c, Gtk.Entry)).set_text('Protected')
    secure, hidden = [c for c in widgets if isinstance(c, Gtk.CheckButton)]
    secure.set_active(True)
    key1, key2 = [c for c in widgets if isinstance(c, Gtk.PasswordEntry)]
    ok = dialog.get_widget_for_response(Gtk.ResponseType.OK)
    assert not ok.get_sensitive()
    key1.set_text('Schlüssel')
    key2.set_text('Schlüssel')
    assert not ok.get_sensitive()
    next(c for c in widgets if isinstance(c, Gtk.DropDown)).set_selected(1)
    assert ok.get_sensitive() and hidden.get_visible() and hidden.get_active()
    key2.set_text('wrong')
    assert not ok.get_sensitive()
    key2.set_text('Schlüssel')
    dialog.response(Gtk.ResponseType.OK)
    wait(lambda: not w.busy)
    settle(a)
    archive_action('Protected.7z', 'Hier entpacken')
    wait(lambda: not w.busy)
    archive_dialog().response(Gtk.ResponseType.CANCEL)
    assert not (src/'Protected').exists()
    settle(a)
    archive_action('Protected.7z', 'Hier entpacken')
    for key in ('wrong', 'Schlüssel'):
        wait(lambda: not w.busy)
        dialog = archive_dialog()
        dialog.get_content_area().get_last_child().set_text(key)
        dialog.response(Gtk.ResponseType.OK)
    wait(lambda: not w.busy)
    settle(a)
    assert (src/'Protected'/'test.txt').read_text() == 'Voyager'
    (src/'Protected'/'test.txt').unlink()
    (src/'Protected').rmdir()
    (src/'Protected.7z').unlink()
    a.refresh()
    settle(a)
    settle(b)
    print('Password dialog OK')
    (src/'copy.txt').write_text('Voyager')
    w.choose(a.book)
    duplicates = w.duplicates()
    main = duplicates.get_child()
    bar = main.get_last_child()
    bar.get_last_child().emit('clicked')
    wait(lambda: bar.get_last_child().get_sensitive())
    scroll = next(c for c in main if isinstance(c, Gtk.ScrolledWindow))
    content = scroll.get_child().get_child()
    assert len(list(content)) == 3
    content.get_first_child().get_next_sibling().emit('clicked')
    new = w.tab()
    settle(new)
    assert new != a and new.selected()[0].get_basename() == 'copy.txt'
    new.book.remove_page(new.book.page_num(new))
    (src/'copy.txt').unlink()
    a.refresh()
    settle(a)
    print('Duplicate dialog OK')
    (src/'second.txt').write_text('2')
    a.refresh()
    settle(a)
    w.choose(a.book)
    a.selection.select_all()
    assert w.key(None,v.Gdk.KEY_F2,0,0)
    dialog = archive_dialog()
    pattern = next(c for c in dialog.get_content_area().get_first_child() if isinstance(c, Gtk.Entry))
    ok = dialog.get_widget_for_response(Gtk.ResponseType.OK)
    pattern.set_text('same')
    assert not ok.get_sensitive()
    pattern.set_text('{name}_{n}')
    assert ok.get_sensitive()
    dialog.response(Gtk.ResponseType.OK)
    wait(lambda: not w.busy)
    settle(a)
    settle(b)
    results = list(src.glob('*_00?.txt'))
    assert len(results)==2
    for result in results:
        result.rename(src/(result.name.split('_')[0]+'.txt'))
    (src/'second.txt').unlink()
    a.refresh()
    settle(a)
    print('Batch rename dialog OK')
    def rename_one(old, new, bounds, menu=False):
        w.choose(a.book)
        pos = next(i for i in range(a.selection.get_n_items()) if a.selection.get_item(i).get_name()==old)
        a.selection.select_item(pos, True)
        if menu:
            a.file_menu(10,10,True)
            next(btn for btn in a.popup.get_child() if isinstance(btn,Gtk.Button) and btn.get_tooltip_text()==v._('Umbenennen')).emit('clicked')
        else:
            assert w.key(None,v.Gdk.KEY_F2,0,0)
        dialog = next(d for d in Gtk.Window.list_toplevels() if isinstance(d,Gtk.Dialog) and d.get_transient_for()==w)
        entry = dialog.get_content_area().get_last_child()
        assert entry.get_selection_bounds()==bounds, entry.get_selection_bounds()
        for bad in ('', '.', '..', '../escape',old):
            entry.set_text(bad)
            assert not dialog.get_widget_for_response(Gtk.ResponseType.OK).get_sensitive()
        entry.set_text(new)
        dialog.response(Gtk.ResponseType.OK)
        wait(lambda:not w.busy)
        settle(a)
        settle(b)
        if (src/old).exists():
            return False
        assert a.selected()[0].get_basename()==new
        return True
    assert rename_one('test.txt','Grüße.txt',(0,4))
    assert rename_one('Grüße.txt','test.txt',(0,5),True)
    (src/'a.b').mkdir()
    a.refresh()
    settle(a)
    a.selection.select_item(0, True)
    def folder_action(label):
        a.file_menu(10,10,True)
        buttons = []
        for child in a.popup.get_child():
            if isinstance(child, Gtk.Button):
                buttons.append(child)
            elif isinstance(child, Gtk.Box):
                buttons.extend(list(child))
        next(c for c in buttons if c.get_tooltip_text()==v._(label)).emit('clicked')
    folder_action('Speicherplatzanalyse')
    usage = next(d for d in Gtk.Window.list_toplevels()
                 if d.get_transient_for()==w and d.get_title()==v._('Speicherplatzanalyse'))
    wait(lambda: list(usage.get_child())[1].get_visible())
    assert list(usage.get_child())[0].get_first_child().get_next_sibling().get_text()==str(src/'a.b')
    usage.close()
    usage = w.usage()
    controls = list(usage.get_child())
    wait(lambda: controls[1].get_visible())
    def entries():
        return list(controls[3].get_child().get_child())
    assert len(entries()) == 3
    target = next(item for item in entries() if item.get_tooltip_text()=='a.b')
    target.emit('clicked')
    wait(lambda: controls[1].get_visible())
    assert not entries()
    controls[0].get_first_child().emit('clicked')
    wait(lambda: controls[1].get_visible())
    assert len(entries()) == 3
    next(item for item in entries() if item.get_tooltip_text()=='test.txt').emit('clicked')
    revealed = w.tab()
    settle(revealed)
    assert revealed.selected()[0].get_basename()=='test.txt'
    revealed.close()
    assert w.tab()==a
    a.selection.select_item(0, True)
    print('Disk usage dialog OK')
    folder_action('Zu Favoriten hinzufügen')
    folder_action('Grün')
    orig = str(src/'a.b')
    saved = v.bookmarks.Bookmarks()
    assert orig in saved.favorites and saved.colors[orig]=='Grün'
    assert orig in w.links
    assert any(image.get_gicon().equal(v.bookmarks.ICONS['Grün']) for image,p in w.marks.images.items() if p==orig)
    assert rename_one('a.b','folder',(0,3))
    saved = v.bookmarks.Bookmarks()
    assert saved.favorites==[str(src/'folder')] and saved.colors=={str(src/'folder'):'Grün'}
    folder_action('Markierung entfernen')
    folder_action('Aus Favoriten entfernen')
    saved = v.bookmarks.Bookmarks()
    assert not saved.colors and not saved.favorites
    print('Favorites and colors OK')
    assert not rename_one('test.txt','folder',(0,4))
    assert (src/'test.txt').read_text()=='Voyager' and (src/'folder').is_dir()
    next(d for d in Gtk.Window.list_toplevels() if isinstance(d,Gtk.Dialog) and d.get_transient_for()==w).response(Gtk.ResponseType.OK)
    (src/'folder').rmdir()
    a.refresh()
    settle(a)
    print('Rename OK')
    header = b.columns
    wait(lambda: header.headings['size'].get_width() > 0)
    def center(key):
        group = header.headings[key]
        return group.translate_coordinates(header.line,0,0)[-2]+group.get_width()/2
    def drag(x, delta):
        header.drag.emit('drag-begin', x, 6.)
        header.drag.emit('drag-update', delta, 0.)
        header.drag.emit('drag-end', delta, 0.)
    assert w.visible_fields == v.columns.DEFAULT
    width = header.headings['size'].get_width()
    drag(center('size')+width/2-3, 38.)
    wait(lambda: header.headings['size'].get_width()==width+38)
    assert b.selection.get_item(0).bound_row().size.get_width() == width+38
    drag(center('size'), center('name')-center('size'))
    assert list(header.headings)[0]=='size'
    saved = v.columns.Layout()
    assert saved.order[0]=='size' and saved.widths['size']==width+38
    assert b.sort_key=='name' and not b.descending
    print('Width and order OK', saved.widths, saved.order[:3])
    header.click.emit('pressed', 1, 50., 10.)
    wait(lambda: header.menu.get_visible())
    header.buttons['owner::user'].set_active(True)
    assert 'owner::user' in v.columns.Layout().visible and a.columns.buttons['owner::user'].get_active()
    header.menu.popdown()
    w.set_columns(set(v.columns.FIELDS))
    adj = b.scroll.get_hadjustment()
    wait(lambda: adj.get_upper() > adj.get_page_size()+300)
    adj.set_value(250)
    wait(lambda: header.get_hadjustment().get_value()==250)
    row = b.selection.get_item(0).bound_row()
    assert row.fields['mode'].get_text().startswith('-')
    assert header.get_hadjustment().get_upper() == adj.get_upper()
    print('Columns OK',adj.get_upper(),header.get_hadjustment().get_upper())
    w.set_columns(v.columns.DEFAULT.copy())
    a.view.grab_focus()
    w.choose(a.book)
    print('start',a.status.get_text())
    assert a.selection.get_n_items()==1
    a.selection.select_item(0, True)
    preview = w.preview
    wait(lambda: preview.stack.get_visible_child() == preview.scroll)
    assert preview.text.get_buffer().props.text == 'Voyager'
    w.preview_toggle.set_active(False)
    assert not preview.get_visible() and not preview.text.get_buffer().props.text
    def press(widget, key, mods=0):
        return any(c.emit('key-pressed', key, 0, v.Gdk.ModifierType(mods))
                   for c in widget.observe_controllers()
                   if isinstance(c, Gtk.EventControllerKey)
                   and c.get_propagation_phase() == Gtk.PropagationPhase.CAPTURE)

    for view, close_key in [(a.view, v.Gdk.KEY_Escape), (a.tiles, v.Gdk.KEY_space)]:
        assert not press(view, v.Gdk.KEY_space, v.Gdk.ModifierType.CONTROL_MASK)
        assert press(view, v.Gdk.KEY_space)
        dialog = next(d for d in Gtk.Window.list_toplevels()
                      if d.get_transient_for() == w and isinstance(d.get_child(), v.Preview))
        large = dialog.get_child()
        wait(lambda: large.text.get_buffer().props.text == 'Voyager')
        assert press(dialog, close_key)
        wait(lambda: large.closed)
        assert not preview.get_visible()
    print('Quick view OK')
    w.preview_toggle.set_active(True)
    folder = root/'sort'
    folder.mkdir()
    for name in ('Alpha','Beta'):
        (folder/name).mkdir()
    for name, length in [('small', 9), ('large', 10000)]:
        (folder/name).write_bytes(b'x'*length)
    b.go(Gio.File.new_for_path(str(folder)))
    settle(b)
    def order():
        return [info.get_name() for info in b.selection.get_model()]
    def click_column(key):
        x = center(key)
        header.drag.emit('drag-begin', x, 6.)
        header.drag.emit('drag-end', 0., 0.)
    wait(lambda: header.headings['size'].get_width()>0)
    click_column('size')
    wait(lambda: order()==['Alpha','Beta','small','large'])
    assert b.sort_key == 'size' and not b.descending
    click_column('size')
    wait(lambda: order()==['Beta','Alpha','large','small'])
    assert header.headings['size'].arrow.get_text().strip()=='▾'
    click_column('name')
    wait(lambda: order()==['Alpha','Beta','large','small'])
    click_column('name')
    wait(lambda: order()==['Beta','Alpha','small','large'])
    assert a.sort_key=='name' and not a.descending
    for field in v.columns.FIELDS:
        b.sort_by(field)
        wait(lambda: b.selection.get_model().get_pending()==0)
    b.sort_by('name')
    b.selection.select_item(0, True)
    b.selection.select_item(2, False)
    assert len(b.selected_files())==2 and b.single_info() is None
    b.flip()
    assert len(b.selected_files())==2
    b.selection.unselect_item(0)
    assert b.single_info()
    b.flip()
    b.selection.unselect_all()
    print('Sorting and multiple selection OK')
    import cairo
    samples = root/'samples'
    samples.mkdir()
    with cairo.PDFSurface(str(samples/'example.pdf'), 200, 300) as surface:
        cairo.Context(surface).show_page()
    cairo.ImageSurface(cairo.FORMAT_ARGB32, 32, 16).write_to_png(str(samples/'example.png'))
    b.go(Gio.File.new_for_path(str(samples)))
    settle(b)
    w.choose(b.book)
    b.flip()
    wait(lambda: any(t.pic.get_paintable() for t in w.image_tiles))
    assert b.zoom_bar.get_visible()
    for percent in (50,180,120):
        b.zoom_slider.set_value(percent)
        wait(lambda: any(t.frame.get_width()==round(205*percent/100)-4 and t.pic.get_width()==t.frame.get_width() for t in w.image_tiles))
    print("Thumbnails OK")
    b.flip()
    for i, image_width in enumerate((800, 1200)):
        b.selection.select_item(i, True)
        wait(lambda: preview.picture.get_paintable() is not None)
        assert preview.picture.get_paintable().get_width() == image_width
    b.selection.select_item(0, True)
    a.view.grab_focus()
    w.choose(a.book)
    wait(lambda: preview.stack.get_visible_child() == preview.scroll)
    assert preview.name.get_text() == 'test.txt'
    assert not preview.picture.get_paintable()
    assert a.view is a.tiles and b.view is b.listing
    a.flip()
    assert a.view is a.listing and a.selected()[0].get_basename() == 'test.txt'
    a.flip()
    w.choose(b.book)
    assert w.search_stack.get_visible_child() == b.search
    b.search.set_text('example.png')
    wait(lambda: b.selection.get_n_items() == 1)
    b.clear_search()
    w.choose(a.book)
    wait(lambda: b.selection.get_n_items() == 2)
    print('Preview OK',w.get_width(),preview.get_width())
    # Recursive results must retain their true source even with duplicate names.
    with tempfile.TemporaryDirectory() as work:
        scope = Path(work)/'Downloads'
        scope.mkdir()
        (Path(work)/'photo3.jpg').touch()
        (scope/'photo1.JPG').touch()
        (scope/'nested').mkdir()
        (scope/'nested/photo1.JPG').touch()
        (scope/'nested/photo22.jpg').touch()
        (scope/'outside').symlink_to(work, target_is_directory=True)
        page = w.add_tab(w.active, Gio.File.new_for_path(str(scope)))
        settle(page)
        assert w.search_stack.get_visible_child() == page.search
        page.search.set_text('PHOTO?.jpg')
        wait(lambda: page.selection.get_n_items() == 1)
        page.search.emit('activate')
        wait(lambda: page.scan_status == v._('Mit Unterordnern'))
        page.selection.select_all()
        assert {file.get_path() for file in page.selected_files()} == {
            str(scope/'photo1.JPG'), str(scope/'nested/photo1.JPG')}
        page.selection.select_item(1, True)
        assert page.selected()[0].get_path() in (str(scope/'nested/photo1.JPG'), str(scope/'photo1.JPG'))
        w.choose(b.book)
        assert w.search_stack.get_visible_child() == b.search and not b.search.get_text()
        w.choose(page.book)
        assert w.search_stack.get_visible_child() == page.search
        page.search.set_text('*[0-9].jpg')
        page.search.emit('activate')
        wait(lambda: page.scan_status == v._('Mit Unterordnern'))
        assert page.selection.get_n_items() == 3
        page.search.emit('activate')
        page.search.emit('stop-search')
        assert not page.scan and not page.search.get_text()
        page.close()
        assert w.tab() == a
        print('Scoped search OK')
    w.layout(4)
    for book in w.books:
        settle(w.tab(book))
    w.layout(2)
    w.choose(w.books[0])
    w.add_tab(w.active, Gio.File.new_for_path('/'))
    t=w.tab()
    settle(t)
    assert t.place.get_path()=='/'
    t.close()
    w.closed_tabs.clear()
    ctrl = v.Gdk.ModifierType.CONTROL_MASK
    shift = v.Gdk.ModifierType.SHIFT_MASK
    assert w.key(None, v.Gdk.KEY_t, 0, ctrl)
    restore = w.tab()
    settle(restore)
    restore.go(Gio.File.new_for_path(tmp))
    settle(restore)
    restore.travel(-1)
    settle(restore)
    restore.flip()
    tiled = restore.view is restore.tiles
    restore.search.set_text('*.txt')
    restore.sort_by('name')
    descending = restore.descending
    assert w.key(None, v.Gdk.KEY_w, 0, ctrl)
    assert w.tab() == a
    page2 = w.add_tab(w.books[1], Gio.File.new_for_path(str(dst)))
    settle(page2)
    page2.close()
    assert len(w.closed_tabs) == 2
    assert w.key(None, v.Gdk.KEY_T, 0, ctrl | shift)
    back2 = w.tab()
    settle(back2)
    assert back2.book == w.books[1] and back2.place.get_path() == str(dst)
    assert w.key(None, v.Gdk.KEY_t, 0, ctrl | shift)
    back = w.tab()
    settle(back)
    assert back.book == w.books[0] and back.place.equal(v.HOME)
    assert (back.view is back.tiles) == tiled and back.descending == descending
    assert back.search.get_text() == '*.txt' and back.forward.get_sensitive()
    assert not w.closed_tabs
    back.travel(1)
    settle(back)
    assert back.place.get_path() == tmp
    back.close()
    back2.close()
    w.layout(1)
    fallback = w.reopen_tab()
    settle(fallback)
    assert fallback.book == w.books[0] and fallback.place.get_path() == str(dst)
    fallback.close()
    w.layout(2)
    w.choose(w.books[0])
    w.closed_tabs.clear()
    a.close()
    assert not w.closed_tabs and w.tab() == a
    print('Reopen closed tabs OK')
    vanished = root/'vanished'
    vanished.mkdir()
    lost = w.add_tab(w.active, Gio.File.new_for_path(str(vanished)))
    settle(lost)
    lost.close()
    vanished.rmdir()
    errors = []
    original = w.message
    w.message = errors.append
    try:
        w.reopen_tab()
        wait(lambda: bool(errors))
        assert w.tab() == a and not w.closed_tabs
    finally:
        w.message = original
    print('Missing tab folder OK')
    assert w.tab() == a
    a.up()
    settle(a)
    assert a.place.get_path()==tmp
    a.flip()
    a.selection.select_item(0, True)
    assert a.selected()[0].equal(v.HOME)
    dialog = a.properties()
    wait(lambda: hasattr(dialog, 'button'))
    nested = src/'nested'
    nested.mkdir()
    (nested/'sample').write_bytes(b'x'*32768)
    dialog.button.emit('clicked')
    wait(lambda: dialog.job is None)
    print('Usage',dialog.usage.get_text())
    assert int(dialog.usage.get_text().split('(')[1].split(' ')[0]) >= 32768
    (nested/'sample').unlink()
    nested.rmdir()
    selected = a.single_info()
    assert selected.has_attribute(v.properties.SIZE)
    assert selected.bound_row().size.get_text() == selected.get_attribute_string(v.properties.SIZE)
    dialog.close()
    a.flip()
    a.travel(-1)
    settle(a)
    assert a.place.equal(v.HOME)
    w.toggle()
    settle(a)
    assert a.selection.get_n_items()==2
    w.toggle()
    settle(a)
    b.go(Gio.File.new_for_path(str(dst)))
    settle(b)
    calls=[]
    w.message=lambda *args: calls.append(args)
    locked=root/'locked'
    locked.mkdir(mode=0)
    try:
        a.go(Gio.File.new_for_path(str(locked)))
        settle(a)
        print('locked',calls[-1][0])
        assert len(calls[-1])==3 and a.place.equal(v.HOME)
    finally:
        locked.chmod(0o700)
    def transfer(move):
        w.choose(w.books[0])
        a.selection.select_item(0, True)
        calls.clear()
        w.transfer(move)
        assert w.busy
        wait(lambda:not w.busy or bool(calls))
        settle(a)
        settle(b)
    if __import__('os').environ.get('VOYAGER_TEST_CLIPBOARD'):
        a.go(Gio.File.new_for_path(str(src)))
        settle(a)
        a.selection.select_item(0, True)
        calls.clear()
        def actions(tab, on_item):
            tab.file_menu(10, 10, on_item)
            return {item.get_tooltip_text(): item for item in tab.popup.get_child() if isinstance(item, Gtk.Button)}
        entries=actions(a, True)
        assert all(entries[v._(label)].get_sensitive() for label in ('Kopieren','Verschieben','Neuer Ordner'))
        entries[v._('Löschen')].emit('clicked')
        assert 'test.txt' in calls[-1][0] and (src/'test.txt').exists()
        calls.clear()
        actions(a,True)[v._('Kopieren')].emit('clicked')
        b.file_menu(10, 10, False)
        entries=actions(b, False)
        assert not entries[v._('Kopieren')].get_sensitive()
        assert not entries[v._('Verschieben')].get_sensitive()
        item=entries[v._('Einfügen')]
        assert item.get_sensitive()
        item.emit('clicked')
        wait(lambda: w.busy or (dst/"test.txt").exists())
        wait(lambda:not w.busy)
        settle(a)
        settle(b)
        assert (dst/'test.txt').read_text()=='Voyager'
        (dst/'test.txt').unlink()
        a.selection.select_item(0, True)
        a.copy_files(True)
        b.paste_files(b.place)
        wait(lambda: (dst/'test.txt').exists() and not w.busy)
        assert not (src/'test.txt').exists()
        (dst/'test.txt').rename(src/'test.txt')
        a.refresh()
        settle(a)
        settle(b)
        calls.clear()
        actions(b, False)[v._('Neuer Ordner')].emit('clicked')
        calls[-1][3].set_text('New')
        calls[-1][1]()
        wait(lambda:not w.busy)
        settle(a)
        settle(b)
        assert (dst/'New').is_dir()
        from unittest.mock import patch, Mock
        a.selection.select_item(0, True)
        chooser=Mock()
        chooser.select_folder_finish.return_value=Gio.File.new_for_path(str(dst/'New'))
        with patch.object(Gtk,'FileDialog',return_value=chooser):
            actions(a, True)[v._('Verschieben')].emit('clicked')
            chooser.select_folder.call_args.args[2](chooser,None)
        wait(lambda:not w.busy)
        assert (dst/'New'/'test.txt').read_text()=='Voyager' and not (src/'test.txt').exists()
        (dst/'New'/'test.txt').rename(src/'test.txt')
        (dst/'New').rmdir()
        settle(a)
        settle(b)
        a.refresh()
        settle(a)
        print('Context menu OK')
    transfer(False)
    assert (dst/'test.txt').read_text()=='Voyager'
    (dst/'test.txt').write_text('old')
    transfer(False)
    assert (dst/'test.txt').read_text()=='old' and len(calls)==1
    calls[0][1]()
    wait(lambda:not w.busy)
    settle(a)
    settle(b)
    assert (dst/'test (2).txt').read_text()=='Voyager'
    (dst/'test.txt').unlink()
    transfer(True)
    assert not (src/'test.txt').exists() and (dst/'test.txt').read_text()=='Voyager'
    mixed = root/'mixed'
    mixed.mkdir()
    (mixed/'folder').mkdir()
    (mixed/'folder'/'nested.txt').write_text('inside')
    (mixed/'file.txt').write_text('outside')
    a.go(Gio.File.new_for_path(str(mixed)))
    settle(a)
    a.selection.select_all()
    assert len(a.selected_files())==2
    calls.clear()
    w.choose(a.book)
    assert w.key(None,v.Gdk.KEY_Delete,0,0)
    assert 'folder' in calls[-1][0] and 'file.txt' in calls[-1][0]
    files=a.selected_files()
    assert v.drag_action(files,b.place,0)==v.Gdk.DragAction.MOVE
    assert v.drag_action(files,b.place,v.Gdk.ModifierType.CONTROL_MASK)==v.Gdk.DragAction.COPY
    assert v.drag_action(files,b.place,v.Gdk.ModifierType.SHIFT_MASK)==v.Gdk.DragAction.MOVE
    w.transfer(False)
    wait(lambda:not w.busy)
    settle(a)
    settle(b)
    assert (dst/'folder'/'nested.txt').read_text()=='inside'
    assert (dst/'file.txt').read_text()=='outside'
    v.show_location(app, Gio.File.new_for_path(str(dst/'file.txt')), 'ShowItems')
    shown=w.tab()
    settle(shown)
    assert shown.single_info().get_name()=='file.txt'
    shown.close()
    print('OK')
    w.set_columns({'size','mode','owner::user'})
    wait(lambda: w.zoom_timer is None)
    restarted = v.Window(app)
    assert restarted.zoom.get_value()==120
    assert restarted.visible_fields == {'size','mode','owner::user'}
    assert restarted.column_layout.order[0]=='size'
    assert restarted.column_layout.widths['size']==width+38
    restarted.tab().columns.reset()
    assert not v.columns.Layout().widths and v.columns.Layout().order==v.columns.ALL
    restarted.destroy()
    w.destroy()

# Cross-device folder transfer, including a symlink and a failed copy.
with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir='/dev/shm') as other:
    src, dst = Path(tmp)/'source', Path(other)/'target'
    (src/'inner').mkdir(parents=True)
    (src/'inner'/'file').write_text('content')
    (src/'link').symlink_to('inner/file')
    def file(path):
        return Gio.File.new_for_path(str(path))
    src.chmod(0o750)
    (src/'inner').chmod(0o755)
    duplicate = src.with_name('duplicate')
    v.copy_entry(file(src), file(duplicate))
    assert duplicate.stat().st_mode & 0o777 == 0o750
    assert (duplicate/'link').is_symlink()
    (duplicate/'inner'/'file').write_text('keep')
    try:
        v.copy_entry(file(src), file(duplicate))
    except GLib.Error as exc:
        assert v.error_is(exc, Gio.IOErrorEnum.EXISTS)
    else:
        raise AssertionError('existing destination replaced')
    assert (duplicate/'inner'/'file').read_text() == 'keep'
    assert not list(src.parent.glob('.voyager-*'))
    v.move_entry(file(src), file(dst))
    assert dst.stat().st_mode & 0o777 == 0o750
    assert (dst/'inner').stat().st_mode & 0o777 == 0o755
    assert not src.exists() and (dst/'link').is_symlink() and (dst/'link').read_text()=='content'
    if Path(tmp).stat().st_dev != Path(other).stat().st_dev:
        v.os.mkfifo(dst/'pipe')
        try:
            v.move_entry(file(dst),file(src))
        except ValueError:
            assert not src.exists() and not list(src.parent.glob('.voyager-*'))
            assert (dst/'inner'/'file').read_text()=='content'
        else:
            raise AssertionError('unsupported file was not rejected')
        print('Cross-device folder move OK')
