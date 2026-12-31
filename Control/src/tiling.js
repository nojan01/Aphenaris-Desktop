// SPDX-License-Identifier: GPL-2.0-or-later
// © 2026 N. Jander
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

function target(area, x, y, anchor) {
    const right = area.x + area.width, bottom = area.y + area.height;
    if (anchor) {
        x = Math.max(area.x, Math.min(right, x));
        y = Math.max(area.y, Math.min(bottom, y));
        const width = Math.abs(x - anchor.x), height = Math.abs(y - anchor.y);
        if (width < 160 || height < 100) return null;
        return {x: Math.min(x, anchor.x), y: Math.min(y, anchor.y), width, height};
    }
    const dx = Math.min(x - area.x, right - 1 - x);
    const dy = Math.min(y - area.y, bottom - 1 - y);
    const corner = dx < 64 && dy < 64;
    // Leave ordinary side tiling and top maximization to Mutter.
    if (!corner && (dx >= 12 || Meta.prefs_get_edge_tiling())) return null;
    const midX = area.x + Math.floor(area.width / 2);
    const midY = area.y + Math.floor(area.height / 2);
    const left = x < midX, top = y < midY;
    return {
        x: left ? area.x : midX,
        y: !corner || top ? area.y : midY,
        width: left ? midX - area.x : right - midX,
        height: !corner ? area.height : top ? midY - area.y : bottom - midY,
    };
}

export class Tiling {
    constructor(settings) {
        this.settings = settings;
        this.begin = global.display.connect('grab-op-begin', (_, win, op) => {
            this.reset();
            if (!settings.get_boolean('window-tiling') || !win ||
                ![Meta.GrabOp.MOVING, Meta.GrabOp.MOVING_UNCONSTRAINED].includes(op) ||
                win.get_window_type() !== Meta.WindowType.NORMAL || win.is_fullscreen() ||
                !win.allows_resize() || !win.allows_move() || Main.overview.visible ||
                Main.sessionMode.currentMode !== 'user') return;
            this.win = win;
            this.unmanaged = win.connect('unmanaged', () => this.reset());
            this.sample();
            this.timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 25, () => {
                this.sample();
                return GLib.SOURCE_CONTINUE;
            });
        });
        this.end = global.display.connect('grab-op-end', (_, win) => {
            if (!this.win || this.win !== win) return;
            this.sample();
            const rect = this.rect;
            // Escape ends the grab while the mouse button is still down.
            const cancelled = global.get_pointer()[2] & Clutter.ModifierType.BUTTON1_MASK;
            this.reset();
            if (cancelled || !rect || win.is_fullscreen() || !win.allows_resize()) return;
            if (win.get_maximized()) win.unmaximize(Meta.MaximizeFlags.BOTH);
            win.move_resize_frame(true, rect.x, rect.y, rect.width, rect.height);
        });
        this.changed = settings.connect('changed::window-tiling', () => this.reset());
        this.mode = Main.sessionMode.connect('updated', () => this.reset());
        this.monitors = Main.layoutManager.connect('monitors-changed', () => this.reset());
    }

    sample() {
        const [x,y,mods] = global.get_pointer();
        const monitor = Main.layoutManager.monitors.find(m =>
            x >= m.x && y >= m.y && x < m.x + m.width && y < m.y + m.height);
        if (!monitor) {
            this.rect = this.anchor = null;
            this.overlay?.hide();
            return;
        }
        const area = Main.layoutManager.getWorkAreaForMonitor(monitor.index);
        if (!(mods & Clutter.ModifierType.SHIFT_MASK)) this.anchor = null;
        else if (this.anchor?.monitor !== monitor.index)
            this.anchor = {monitor: monitor.index,
                x: Math.max(area.x, Math.min(area.x + area.width, x)),
                y: Math.max(area.y, Math.min(area.y + area.height, y))};
        const rect = this.rect = target(area,x,y,this.anchor);
        if (!rect) {
            this.overlay?.hide();
            return;
        }
        if (!this.overlay) {
            this.overlay = new St.Widget({reactive: false,
                style: 'border: 2px solid #68eaff; border-radius: 12px; background-color: rgba(37,161,226,0.22);'});
            Main.uiGroup.add_child(this.overlay);
        }
        this.overlay.set_position(rect.x, rect.y);
        this.overlay.set_size(rect.width, rect.height);
        this.overlay.show();
    }

    reset() {
        if (this.timer) GLib.Source.remove(this.timer);
        this.timer = 0;
        if (this.win) this.win.disconnect(this.unmanaged);
        this.win = this.anchor = this.rect = null;
        this.overlay?.destroy();
        this.overlay = null;
    }

    destroy() {
        this.reset();
        global.display.disconnect(this.begin);
        global.display.disconnect(this.end);
        this.settings.disconnect(this.changed);
        Main.sessionMode.disconnect(this.mode);
        Main.layoutManager.disconnect(this.monitors);
    }
}
