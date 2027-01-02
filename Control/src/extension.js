import {Night} from './night.js';
import {DesktopWidgets} from './widgets.js';
import {MonitorSpaces} from './monitorSpaces.js';
import {Mission} from './mission.js';
import {nova} from './nova.js';
import {ProfileDock} from './profileDock.js';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import {DesktopModes,modes} from './desktopModes.js';
import {Tiling} from './tiling.js';
import {HoverPreview} from './hoverPreview.js';
import {exportWindows} from './appWindows.js';
// Aphenaris integration of Dash to Dock 100-2, GPL-2.0-or-later.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {DockManager} from './docking.js';
import Aurora from './aurora.js';
import Orbit from './orbit.js';
import {TopBar} from './panel.js';
import {Saver} from './saver.js';
import Screens from './screens.js';

export let dockManager = null;

export default class Control extends Extension {
    enable() {
        this.control=this.getSettings('org.gnome.shell.extensions.aphenaris-control');
        this.modules=new Map();
        this.desktopModes=new DesktopModes(this);
        this.profileDock=new ProfileDock(this.desktopModes);
        this.shortcuts=[];
        this.syncShortcuts();
        this.monitorSpaces=new MonitorSpaces(this);
        this.saver=new Saver(this.control,this.dir);
        this.tiling=new Tiling(this.control,this.monitorSpaces);
        this.windowList=exportWindows();
        this.ui=new Gio.Settings({schema_id:'org.gnome.desktop.interface'});
        this.access=new Gio.Settings({schema_id:'org.gnome.desktop.a11y.interface'});
        this.scheme=this.ui.connect('changed::color-scheme',()=>this.style());
        this.contrast=this.access.connect('changed::high-contrast',()=>this.style());
        this.style();
        this.icons=this.getSettings('org.gnome.shell.extensions.aphenaris-dock');
        // Flatpak can replace its export directories during a transaction.
        this.iconWatches=[];
        const userRoot=GLib.getenv('FLATPAK_USER_DIR') ||
            GLib.build_filenamev([GLib.get_user_data_dir(),'flatpak']);
        for (const root of [userRoot,'/var/lib/flatpak']) {
            try {
                const marker=Gio.File.new_for_path(root).get_child('.changed');
                const watch=marker.monitor_file(Gio.FileMonitorFlags.NONE,null);
                watch.connect('changed',()=>this.refreshIcons());
                this.iconWatches.push(watch);
            } catch (error) {
                console.debug('Aphenaris Flatpak: '+error.message);
            }
        }
        // Monitor desktop entries directly even if GAppInfo's cache stays invalidated.
        for (const root of [GLib.get_user_data_dir(),...GLib.get_system_data_dirs()]) {
            const dir=Gio.File.new_for_path(GLib.build_filenamev([root,'applications']));
            try {
                const watch=dir.monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES,null);
                watch.connect('changed',(_watch,file,other)=>{
                    if ([file,other].some(f=>f?.get_basename()?.endsWith('.desktop')))
                        this.refreshIcons();
                });
                this.iconWatches.push(watch);
            } catch(error) { console.debug('Aphenaris icons: '+error.message); }
        }
        this.monitor=Gio.AppInfoMonitor.get();
        this.installed=this.monitor.connect('changed',()=>this.refreshIcons());
        this.iconSignal=this.icons.connect('changed',(_,key)=>{
            if (['icon-mode','desktop-icons'].includes(key)) this.refreshIcons(true);
        });
        this.refreshIcons();
        this.signal=this.control.connect('changed',(_s,key)=>{
            if (key==='profile-shortcuts' || key==='aphenaris-nova' || key==='aphenaris-mission') this.syncShortcuts();
            if (key==='panel') this.syncPanel();
            if (key==='appearance') this.style();
            if (['dock','orbit','background'].includes(key)) this.sync(key);
        });
        this.night=new Night(this.control,this.ui);
        this.widgets=new DesktopWidgets(this);
        this.syncPanel();
        for (const key of ['dock','orbit','background']) this.sync(key);
    }

    openAtlas() {
        Gio.Subprocess.new(['/usr/bin/python3',this.dir.get_child('atlas.py').get_path()],Gio.SubprocessFlags.NONE);
    }

    openMission() {
        if(this.mission){this.mission.close();return;}
        if(Main.sessionMode.currentMode!=='user')return;
        if(Main.overview.visible)Main.overview.hide();
        try { new Mission(this); }
        catch(e){this.mission?.close();console.error(e);}
    }

    openNova() { nova(this); }

    syncShortcuts() {
        for (const name of this.shortcuts) Main.wm.removeKeybinding(name);
        this.shortcuts=[];
        const missionKey='aphenaris-mission';
        if(this.control.get_strv(missionKey).length && Main.wm.addKeybinding(missionKey,this.control,
            Meta.KeyBindingFlags.IGNORE_AUTOREPEAT,Shell.ActionMode.NORMAL,()=>this.openMission())!==Meta.KeyBindingAction.NONE)
            this.shortcuts.push(missionKey);
        const novaKey='aphenaris-nova';
        if(this.control.get_strv(novaKey).length && Main.wm.addKeybinding(novaKey,this.control,
            Meta.KeyBindingFlags.IGNORE_AUTOREPEAT,Shell.ActionMode.NORMAL,()=>this.openNova())!==Meta.KeyBindingAction.NONE)
            this.shortcuts.push(novaKey);
        if (!this.control.get_boolean('profile-shortcuts')) return;
        modes.forEach(([id],i)=>{
            const key='aphenaris-profile-'+(i+1);
            const action=Main.wm.addKeybinding(key,this.control,Meta.KeyBindingFlags.IGNORE_AUTOREPEAT,
                Shell.ActionMode.NORMAL|Shell.ActionMode.OVERVIEW,()=>{
                    try {
                        this.desktopModes.switchTo(id);
                        Main.osdWindowManager.show(-1,new Gio.ThemedIcon({name:'preferences-desktop-symbolic'}),this.desktopModes.title(id),null,null);
                    } catch(e) {console.error(e);Main.notifyError('Aphenaris','Profilwechsel fehlgeschlagen.');}
                });
            if (action!==Meta.KeyBindingAction.NONE) this.shortcuts.push(key);
        });
    }

    syncPanel() {
        if(this.control.get_boolean('panel')) {
            this.topBar=new TopBar(this);
            try { this.topBar.enable(); }
            catch(error) {
                console.error(error);
                this.topBar.disable();
                this.topBar=null;
            }
        } else {
            this.topBar?.disable();
            this.topBar=null;
        }
    }

    style(clear=false) {
        const enabled=!clear && this.control.get_boolean('appearance') && !this.access.get_boolean('high-contrast');
        const light=this.ui.get_string('color-scheme')!=='prefer-dark';
        for(const [name,on] of [['vel-day',light],['vel-night',!light]]) {
            if(enabled && on) Main.uiGroup.add_style_class_name(name);
            else Main.uiGroup.remove_style_class_name(name);
        }
        this.topBar?.style();
        this.modules.get('dock')?._schedule();
    }

    refreshIcons(apply=false) {
        this.forceIcons ||= apply;
        if (this.iconTimer) GLib.Source.remove(this.iconTimer);
        this.iconTimer=GLib.timeout_add(GLib.PRIORITY_DEFAULT,450,()=>{
            this.iconTimer=0;
            if (this.iconJob) {
                this.iconsPending=true;
                return GLib.SOURCE_REMOVE;
            }
            const args=['/usr/bin/python3',this.dir.get_child('iconTheme.py').get_path(),'--watch-parent'];
            if (this.forceIcons) args.push('--apply');
            this.forceIcons=false;
            const job=this.iconJob=Gio.Subprocess.new(args,Gio.SubprocessFlags.STDIN_PIPE);
            job.wait_check_async(null,(proc,res)=>{
                try { proc.wait_check_finish(res); }
                catch(e) {
                    if (this.iconJob===job) Main.notifyError('Aphenaris · Symbole',e.message);
                }
                if (this.iconJob!==job) return;
                this.iconJob=null;
                if (this.iconsPending) {
                    this.iconsPending=false;
                    this.refreshIcons();
                }
            });
            return GLib.SOURCE_REMOVE;
        });
    }

    sync(key) {
        if (!this.control.get_boolean(key)) {
            this.stop(key);
            return;
        }
        if (this.modules.has(key)) return;
        const Type={dock:Aurora,orbit:Orbit,background:Screens}[key];
        try {
            if (key==='dock') dockManager=new DockManager(this);
            const module=new Type(this.metadata);
            module.control=this.control;
            if(key==='orbit'){
                module.clipboard=()=>this.topBar?.history;
                module.tools={'Mission Control':()=>this.openMission(),'Atlas':()=>this.openAtlas(),'Nova':()=>this.openNova(),'Aphenaris Control':()=>this.openPreferences()};
            }
            if (key==='dock') module.preview=new HoverPreview(module,this.getSettings('org.gnome.shell.extensions.dash-to-dock'));
            this.modules.set(key,module);
            module.enable();
        } catch(e) {
            console.error(e);
            this.stop(key);
            Main.notifyError('Aphenaris Control',key+' · '+e.message);
        }
    }

    stop(key) {
        const module=this.modules.get(key);
        this.modules.delete(key);
        module?.preview?.destroy();
        try { module?.disable(); } catch(e) { console.error(e); }
        if (key==='dock' && dockManager) {
            try { dockManager.destroy(); } finally { dockManager=null; }
        }
    }

    disable() {
        this.widgets?.destroy();
        this.widgets=null;
        this.night?.destroy();
        this.night=null;
        this.mission?.close();
        this.monitorSpaces?.destroy();
        this.novaDialog?.destroy();
        for (const key of this.shortcuts) Main.wm.removeKeybinding(key);
        this.shortcuts=[];
        this.profileDock?.destroy();
        this.profileDock=null;
        this.desktopModes=null;
        this.tiling?.destroy();
        this.tiling=null;
        this.saver?.destroy();
        this.saver=null;
        this.windowList?.unexport();
        this.windowList=null;
        this.topBar?.disable();
        this.topBar=null;
        this.ui.disconnect(this.scheme);
        this.access.disconnect(this.contrast);
        this.style(true);
        for (const watch of this.iconWatches) watch.cancel();
        this.iconWatches=[];
        this.monitor.disconnect(this.installed);
        this.iconJob?.get_stdin_pipe().close(null);
        this.iconJob=null;
        this.iconsPending=this.forceIcons=false;
        this.icons.disconnect(this.iconSignal);
        if (this.iconTimer) GLib.Source.remove(this.iconTimer);
        this.iconTimer=0;
        this.control.disconnect(this.signal);
        for (const key of ['orbit','background','dock']) this.stop(key);
        this.control=null;
    }
}
