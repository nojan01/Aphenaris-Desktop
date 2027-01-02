// SPDX-License-Identifier: GPL-2.0-or-later
// © 2026 N. Jander
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import {tr} from './velText.js';

export const modes = [
    ['personal',tr('Mein Desktop'),tr('Deine bisherigen Einstellungen.')],
    ['work',tr('Arbeit'),tr('Orbit, Fensteraufteilung, CPU und RAM aktiv. Ruhiger Hintergrund.')],
    ['private',tr('Privat'),tr('Orbit und animierter Hintergrund aktiv. Keine Systemwerte in der Leiste.')],
    ['present',tr('Präsentation'),tr('Orbit, App-Name, Systemwerte und Hintergrundbewegung aus. GNOME-Benachrichtigungen bleiben unverändert.')],
    ['gaming',tr('Gaming'),tr('Orbit, Dock-Zoom, Systemwerte und Hintergrundbewegung aus.')],
];

const quiet = {animated:false,rotate:false};
const statsOff = {'panel-cpu':false,'panel-ram':false,'panel-up':false,'panel-down':false};
const presets = {
    personal:{},
    work:{orbit:true,'window-tiling':true,'panel-cpu':true,'panel-ram':true,...quiet},
    private:{orbit:true,background:true,animated:true,...statsOff},
    present:{'widget-notes':false,'widget-calendar':false,'widget-system':false,orbit:false,'panel-app':false,...statsOff,...quiet},
    gaming:{'widget-notes':false,'widget-calendar':false,'widget-system':false,'widget-weather':false,orbit:false,zoom:0,...statsOff,...quiet},
};

// Only desktop preferences, never launch commands, clipboard, alarms or lock policy.
const groups = {
    mutter:'dynamic-workspaces workspaces-only-on-primary',
    wm:'num-workspaces',
    control:'workspace-edge-drag monitor-independent monitor-pages monitor-selected widget-calendar widget-weather widget-notes widget-system widget-side orbit search-width search-opacity search-gap window-tiling panel-app panel-spaces panel-activities panel-clock panel-transparency panel-cpu panel-ram panel-up panel-down panel-interval background',
    dock:'zoom transparency classic-menu',
    wallpapers:'theme animated rotate interval fade shuffle playlist',
};

export class DesktopModes {
    constructor(owner) {
        this.keys = new Map();
        for (const [group,keys] of Object.entries(groups)) {
            const settings = group==='mutter'?new Gio.Settings({schema_id:'org.gnome.mutter'}):
                group==='wm'?new Gio.Settings({schema_id:'org.gnome.desktop.wm.preferences'}):
                owner.getSettings('org.gnome.shell.extensions.aphenaris-'+group);
            if (group==='control') this.control=settings;
            for (const key of keys.split(' ')) this.keys.set(key,settings);
        }
    }

    get current() { return this.control.get_string('active-profile'); }

    title(id) {
        const name=this.control.get_value('profile-names').deepUnpack()[id]?.trim();
        return name || modes.find(m=>m[0]===id)[1];
    }

    rename(id,text) {
        const names=this.control.get_value('profile-names').deepUnpack();
        const value=text.trim();
        if (value) names[id]=value;
        else delete names[id];
        return this.control.set_value('profile-names',new GLib.Variant('a{ss}',names));
    }

    switchTo(id,reset=false) {
        const previous=this.current;
        if (!modes.some(([name])=>name===id)) throw Error('Unknown profile');
        if (previous===id && !reset) return;
        const saved=this.control.get_value('desktop-profiles').deepUnpack();
        const live={};
        for (const [key,s] of this.keys) live[key]=s.get_value(key);
        saved[previous]=live;
        const base=saved.personal ?? live;
        const next={...live,...base};
        for (const [key,value] of Object.entries(presets[id]))
            next[key]=new GLib.Variant(live[key].get_type_string(),value);
        if (!reset && saved[id]) Object.assign(next,saved[id]);
        saved[id]=next;

        const changes=[];
        for (const [key,s] of this.keys) {
            const v=next[key];
            if (live[key].equal(v)) continue;
            const spec=s.settings_schema.get_key(key);
            if (!v.is_of_type(spec.get_value_type()) || !spec.range_check(v) || !s.is_writable(key))
                throw Error(key);
            changes.push([s,key,v]);
        }
        changes.push([this.control,'desktop-profiles',new GLib.Variant('a{sa{sv}}',saved)],
                     [this.control,'active-profile',new GLib.Variant('s',id)]);
        const done=[];
        try {
            for (const [s,key,v] of changes) {
                const old=s.get_user_value(key);
                if (!s.set_value(key,v)) throw Error(key);
                done.push([s,key,old]);
            }
        } catch(e) {
            for (const [s,key,v] of done.reverse()) {
                if (v===null) s.reset(key);
                else s.set_value(key,v);
            }
            throw e;
        }
    }
}
