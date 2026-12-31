from test import wait, app, tempfile, Path, v, Gio
with tempfile.TemporaryDirectory() as d:
    name = "doublecmd-qt6_1.3.0~0+svn13899+git9fa3c3cb-1_amd64.deb"
    (Path(d)/name).touch()
    v.HOME = Gio.File.new_for_path(d)
    w=v.Window(app)
    w.present()
    grid=w.tab().tiles
    wait(lambda: grid.get_first_child() and grid.get_first_child().get_width()>0)
    tile=grid.get_first_child().get_first_child()
    print(tile.name.get_layout().get_line_count(),tile.name.get_height(),tile.icon.has_css_class("accent"))
    assert tile.name.get_layout().get_line_count()==2 and tile.icon.has_css_class("accent")
    w.destroy()
