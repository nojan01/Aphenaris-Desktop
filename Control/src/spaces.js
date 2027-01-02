import Shell from 'gi://Shell';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

// Take a fresh snapshot when opening the menu. Never keep workspace indices
// across activations: GNOME removes empty dynamic workspaces.
export function spaces(manager=global.workspace_manager) {
    const active=manager.get_active_workspace();
    const pages=[];
    for(let i=0;i<manager.n_workspaces;i++) {
        const ws=manager.get_workspace_by_index(i);
        const windows=ws.list_windows().filter(w=>!w.skip_taskbar &&
            (!w.is_on_all_workspaces() || ws===active));
        pages.push({ws,windows,current:ws===active});
    }
    return pages;
}

export function moveWindow(w,ws) {
    if(!w || ws.index()<0 || !w.get_workspace() || w.is_on_all_workspaces() ||
        w.skip_taskbar || !w.allows_move()) return false;
    w.change_workspace(ws);
    return w.get_workspace()===ws;
}

export function fillSpaces(item,openMission,layout) {
    const menu=item.menu;
    menu.removeAll();
    menu.addAction('Mission Control – Gesamtübersicht',openMission,'view-grid-symbolic');
    const focused=global.display.focus_window;
    const tracker=Shell.WindowTracker.get_default();
    const name=w=>tracker.get_window_app(w)?.get_name() || w.get_wm_class() || 'Fenster';
    const native=spaces();
    const rows=layout?.enabled?layout.ids.flatMap((id,m)=>layout.pages(m).map(i=>{
        const ws=layout.physical(m,i);
        return {ws,m,i,current:layout.selected[m]===i,windows:native[ws.index()].windows.filter(w=>w.get_monitor()===m)};
    })):native;
    for(const {ws,windows,current,m,i} of rows) {
        menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        const title=(m===undefined?'':'Monitor '+(m+1)+' · ')+'Arbeitsfläche '+((i??ws.index())+1);
        const row=menu.addAction(title+'  ·  '+windows.length,()=>{
            if(m!==undefined)layout.activate(m,i);else if(ws.index()>=0) ws.activate(global.get_current_time());
        },current?'emblem-ok-symbolic':'view-grid-symbolic');
        row.add_style_class_name('vel-space');
        row.accessible_name=title+(current?', aktiv':'')+', '+windows.length+' Fenster';
        for(const w of windows) {
            const app=name(w);
            const title=w.get_title()?.replace(/\s+/g,' ').trim();
            const entry=menu.addAction(title && title!==app?app+' – '+title:app,()=>{
                if(w.get_workspace()) layout.focus(w);
            },w.minimized?'window-minimize-symbolic':'focus-windows-symbolic');
            entry.label.set_style('max-width: 24em;');
        }
        if(!current && focused && !focused.skip_taskbar && focused.allows_move() &&
           !focused.is_on_all_workspaces()) {
            const move=menu.addAction('Hierher verschieben'+' · '+name(focused),()=>{
                if(m!==undefined && focused.get_monitor()!==m)focused.move_to_monitor(m);
                if(!moveWindow(focused,ws)) Main.notify('Arbeitsflächen','Fenster kann nicht verschoben werden.');
            },'go-jump-symbolic');
            move.label.set_style('max-width: 24em;');
            move.accessible_name='Verschieben'+' · '+name(focused)+' → '+title;
        }
    }
}
