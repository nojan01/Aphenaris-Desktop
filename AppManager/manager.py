"""Aphenaris App-Manager for GNOME 48."""
from vel_text import tr
import os, sys, time, threading
from pathlib import Path
import gi
gi.require_version('Gtk','4.0')
gi.require_version('Adw','1')
from gi.repository import Adw, Gtk, Gio, GLib
from processes import Sampler, deliver, same, read_process, format_runtime

APP='local.aphenaris.AppManager'
ROOT=Path(__file__).resolve().parent
GLib.set_prgname(APP)
GLib.set_application_name(tr('Aphenaris App-Manager'))

def icon_button(icon,label,fn):
    button=Gtk.Button(icon_name=icon,valign=Gtk.Align.CENTER)
    button.add_css_class('flat')
    button.update_property([Gtk.AccessibleProperty.LABEL],[label])
    motion=Gtk.EventControllerMotion()
    timer=0
    tip=None

    def hide(*args):
        nonlocal timer,tip
        if timer:
            GLib.source_remove(timer)
            timer=0
        if tip:
            old,tip=tip,None
            old.set_visible(False)
            old.unparent()

    def show():
        nonlocal timer,tip
        timer=0
        if button.get_mapped() and button.is_sensitive():
            tip=Gtk.Popover(position=Gtk.PositionType.TOP,autohide=False,focusable=False,
                            can_target=False,child=Gtk.Label(label=label))
            tip.set_parent(button)
            tip.set_offset(0,-6)
            tip.popup()
        return False

    def enter(*args):
        nonlocal timer
        hide()
        timer=GLib.timeout_add(450,show)

    motion.connect('enter',enter)
    motion.connect('leave',hide)
    button.add_controller(motion)
    button.connect('unmap',hide)
    button.connect('notify::sensitive',hide)
    button.connect('clicked',hide)
    button.connect('clicked',fn)
    return button

def memory(size):
    return (f'{size/2**30:.1f} GiB' if size>=2**30 else f'{size/2**20:.0f} MiB').replace('.',',')

class Manager(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP)
        self.sampler=Sampler()
        self.rows={}
        self.groups={}
        self.busy=False
        self.win=None

    def do_activate(self):
        if self.win:
            self.win.present()
            return
        self.win=Adw.ApplicationWindow(application=self,title=tr('Aphenaris App-Manager'),
            icon_name=APP,default_width=780,default_height=610)
        self.win.connect('close-request',self.close_window)
        outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        toast=Adw.ToastOverlay()
        toast.set_child(outer)
        self.toast=toast
        self.win.set_content(toast)
        provider=Gtk.CssProvider()
        provider.load_from_path(str(ROOT/'aphenaris.css'))
        Gtk.StyleContext.add_provider_for_display(self.win.get_display(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        style=Adw.StyleManager.get_default()
        source=Gio.SettingsSchemaSource.new_from_directory(str(ROOT/'schemas'),Gio.SettingsSchemaSource.get_default(),False)
        self.settings=Gio.Settings.new_full(source.lookup('org.gnome.shell.extensions.aphenaris-control',False),None,None)
        def update(*_):
            if not self.win: return
            for name in ['vel-night','vel-day']: self.win.remove_css_class(name)
            if self.settings.get_boolean('appearance') and not style.get_high_contrast():
                self.win.add_css_class('vel-night' if style.get_dark() else 'vel-day')
        style.connect('notify::dark',update)
        style.connect('notify::high-contrast',update)
        self.settings.connect('changed::appearance',update)
        update()
        header=Adw.HeaderBar()
        self.title=Adw.WindowTitle(title=tr('App-Manager'),subtitle=tr('Anwendungen werden ermittelt …'))
        header.set_title_widget(self.title)
        header.pack_start(Gtk.Image.new_from_icon_name(APP))
        header.pack_end(icon_button('view-refresh-symbolic',tr('Jetzt aktualisieren'),self.refresh))
        outer.append(header)
        self.search=Gtk.SearchEntry(placeholder_text=tr('Anwendung oder Prozess suchen'),margin_start=20,
            margin_end=20,margin_top=16,margin_bottom=12)
        self.search.connect('search-changed',lambda *_: self.filter())
        outer.append(self.search)
        shortcuts=Gtk.ShortcutController()
        shortcuts.set_scope(Gtk.ShortcutScope.MANAGED)
        for key,action in [('<Control>f',self.search.grab_focus),('F5',self.refresh),
                           ('<Control>w',self.win.close)]:
            def invoke(*args,fn=action):
                fn()
                return True
            shortcuts.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string(key),
                                                    Gtk.CallbackAction.new(invoke)))
        self.win.add_controller(shortcuts)
        scroll=Gtk.ScrolledWindow(vexpand=True,hscrollbar_policy=Gtk.PolicyType.NEVER)
        outer.append(scroll)
        body=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,margin_start=20,margin_end=20,margin_bottom=14)
        scroll.set_child(body)
        self.list=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.list.add_css_class('boxed-list')
        body.append(self.list)
        self.empty=Adw.StatusPage(title=tr('Keine Anwendungen gefunden'),icon_name='view-list-symbolic')
        body.append(self.empty)
        self.note=Gtk.Label(wrap=True,margin_bottom=14,margin_start=16,margin_end=16,margin_top=8)
        self.note.add_css_class('dim-label')
        outer.append(self.note)
        self.win.present()
        self.refresh()
        self.timer=GLib.timeout_add_seconds(2,self.refresh)

    def close_window(self,*_):
        GLib.source_remove(self.timer)
        self.win=None
        return False

    def refresh(self,*_):
        if not self.busy:
            self.busy=True
            def scan():
                try: GLib.idle_add(self.render,*self.sampler.snapshot())
                except Exception as e: GLib.idle_add(self.failed,str(e))
            threading.Thread(target=scan,daemon=True).start()
        return True

    def failed(self,error):
        self.busy=False
        if self.win: self.note.set_label(error)
        return False

    def filter(self):
        needle=self.search.get_text().casefold().strip()
        for key,(row,_,_) in self.rows.items():
            group=self.groups[key]
            row.set_visible(needle in group.name.casefold() or
                any(needle in p.command.casefold() or needle==str(p.pid) for p in group.processes))
        self.empty.set_visible(not any(row.get_visible() for row,_,_ in self.rows.values()))

    def create_row(self,g,index):
        row=Adw.ExpanderRow(title=g.name,use_markup=False,title_lines=1)
        info=Gio.DesktopAppInfo.new(g.desktop) if g.desktop.endswith('.desktop') else None
        icon=info.get_icon() if info else None
        image=Gtk.Image.new_from_gicon(icon) if icon else Gtk.Image.new_from_icon_name('application-x-executable')
        image.set_pixel_size(36)
        row.add_prefix(image)
        restart=icon_button('view-refresh-symbolic',tr('Anwendung neu starten'),lambda _:self.ask(g.key,'restart'))
        restart.set_sensitive(bool(info))
        row.add_suffix(restart)
        row.add_suffix(icon_button('window-close-symbolic',tr('Ganze Anwendung beenden'),lambda _:self.ask(g.key,'stop')))
        force=icon_button('process-stop-symbolic',tr('Beenden erzwingen'),lambda _:self.ask(g.key,'force'))
        force.add_css_class('error')
        row.add_suffix(force)
        self.list.insert(row,index)
        self.rows[g.key]=(row,{},info)

    def render(self,groups,fallback):
        self.busy=False
        if not self.win: return False
        self.groups={g.key:g for g in groups}
        for key in list(self.rows):
            if key not in self.groups: self.list.remove(self.rows.pop(key)[0])
        for i,g in enumerate(groups):
            if g.key not in self.rows: self.create_row(g,i)
            row,children,_=self.rows[g.key]
            count=len(g.processes)
            cpu=sum(p.cpu for p in g.processes)
            size=sum(p.rss for p in g.processes)
            state=tr('Reagiert nicht  ·  ') if g.hung else ''
            if g.hung: row.add_css_class('error')
            else: row.remove_css_class('error')
            row.set_subtitle(f'{state}{count} '+(tr('Prozess') if count==1 else tr('Prozesse'))+f'  ·  CPU {cpu:.0f} %  ·  RAM {memory(size)}')
            live={(p.pid,p.start) for p in g.processes}
            for item in list(children):
                if item not in live: row.remove(children.pop(item))
            for p in g.processes:
                item=p.pid,p.start
                if item not in children:
                    sub=Adw.ActionRow(use_markup=False,title_lines=1)
                    for kind,icon,label in [('stop','window-close-symbolic',tr('Prozess beenden')),('force','process-stop-symbolic',tr('Beenden erzwingen'))]:
                        sub.add_suffix(icon_button(icon,label,lambda _,k=g.key,m=kind,n=item:self.ask(k,m,n)))
                    row.add_row(sub)
                    children[item]=sub
                sub=children[item]
                state={'D':tr('E/A wartet'),'T':tr('Angehalten'),'t':tr('Angehalten'),'Z':tr('Beendet'),'S':tr('Wartet')}.get(p.state,tr('Aktiv'))
                sub.set_title(f'{p.command}  ·  PID {p.pid}')
                sub.set_subtitle(f'{state}  ·  {format_runtime(p.elapsed_seconds)}  ·  CPU {p.cpu:.0f} %  ·  {memory(p.rss)}')
        self.title.set_subtitle(f'{len(groups)} '+(tr('Anwendung') if len(groups)==1 else tr('Anwendungen')))
        self.note.set_label(tr('Eingeschränkte Erkennung über systemd. Für GNOME-Fenster bitte erneut anmelden.') if fallback else
            tr('Aktualisierung alle 2 Sekunden  ·  CPU je Kern  ·  RAM als Summe des residenten Speichers'))
        self.filter()
        return False

    def ask(self,key,mode,item=None):
        group=self.groups.get(key)
        if not group: return
        targets=[p for p in group.processes if item is None or item==(p.pid,p.start)]
        if not targets: return
        label={'stop':tr('Beenden'),'force':tr('Beenden erzwingen'),'restart':tr('Neu starten')}[mode]
        name=group.name if not item else f'{targets[0].command} (PID {item[0]})'
        detail=tr('Die gesamte Anwendung mit allen aufgeführten Prozessen ist betroffen.') if not item else tr('Nur dieser Prozess wird beendet. Die Anwendung kann dadurch instabil werden.')
        if mode=='restart': detail+=tr(' Danach wird die Anwendung über ihren Starter neu geöffnet.')
        dialog=Adw.AlertDialog(heading=f'{name} – {label.lower()}?',body=detail+tr(' Nicht gespeicherte Änderungen können verloren gehen.'))
        dialog.add_response('back',tr('Abbrechen'))
        dialog.add_response('ok',label)
        dialog.set_default_response('back')
        dialog.set_close_response('back')
        dialog.set_response_appearance('ok',Adw.ResponseAppearance.DESTRUCTIVE)
        def respond(_,response):
            if response!='ok': return
            current=self.groups.get(key)
            if not current or not all(any(same(p,q) for q in current.processes) for p in targets):
                self.message(tr('Anwendung hat sich geändert. Bitte neu auswählen.'))
                return
            try:
                deliver(targets,mode=='force')
                if mode=='restart':
                    info=self.rows[key][2]
                    GLib.timeout_add(250,self.restart,targets,info,time.monotonic()+8)
                else: self.message(tr('Beenden angefordert.'))
            except (OSError,RuntimeError) as e: self.message(str(e))
            self.refresh()
        dialog.connect('response',respond)
        dialog.present(self.win)

    def message(self,text):
        if self.win: self.toast.add_toast(Adw.Toast(title=text,use_markup=False))

    def restart(self,targets,info,deadline):
        if not self.win: return False
        for p in targets:
            now=read_process(p.pid,time.clock_gettime(time.CLOCK_BOOTTIME))
            if same(p,now) and now.state!='Z':
                if time.monotonic()<deadline: return True
                self.message(tr('Noch laufende Prozesse. Kein Neustart.'))
                return False
        try: info.launch([],self.win.get_display().get_app_launch_context())
        except GLib.Error as e: self.message(e.message)
        return False

if __name__=='__main__':
    sys.exit(Manager().run(sys.argv))
