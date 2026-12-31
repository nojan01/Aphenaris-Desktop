// SPDX-License-Identifier: GPL-2.0-or-later
// © 2026 N. Jander
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {WindowPreviewMenu} from './windowPreview.js';

// A non-modal preview must not take keyboard focus or swallow dock clicks.
export class HoverPreview {
    constructor(dock, settings) {
        this.dock = dock;
        this.settings = settings;
        this.changed = settings.connect('changed::show-windows-preview', () => this.clear());
        this.overview = Main.overview.connect('showing', () => this.clear());
        this.mode = Main.sessionMode.connect('updated', () => this.clear());
        this.event = global.stage.connect('captured-event', (_, event) => {
            if (this.source && (event.type() === Clutter.EventType.KEY_PRESS ||
                (event.type() === Clutter.EventType.BUTTON_PRESS && !this.inside())))
                this.clear();
            return Clutter.EVENT_PROPAGATE;
        });
    }

    inside() {
        const [x,y] = global.get_pointer();
        const target = global.stage.get_actor_at_pos(Clutter.PickMode.REACTIVE,x,y);
        return target && this.menu?.actor.contains(target);
    }

    hover(icon) {
        if (!icon.getInterestingWindows || !icon.app) return;
        if (!icon.hover) {
            if (this.source === icon && !this.menu) this.clear();
            return;
        }
        if (this.source === icon) return;
        this.clear();
        if (!this.settings.get_boolean('show-windows-preview')) return;
        this.source = icon;
        this.destroyId = icon.connect('destroy', () => this.clear());
        this.timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 450, () => {
            this.timer = 0;
            if (!icon.hover || !icon.mapped || this.dock._arrange.drag ||
                Main.overview.visible || Main.sessionMode.currentMode !== 'user' ||
                Main.modalCount || icon._menu?.isOpen || icon._previewMenu?.isOpen ||
                global.get_pointer()[2] & Clutter.ModifierType.BUTTON1_MASK ||
                !icon.getInterestingWindows().length) {
                this.clear();
                return GLib.SOURCE_REMOVE;
            }
            const menu = this.menu = new WindowPreviewMenu(icon);
            menu._redisplay();
            menu.open();
            icon.emit('menu-state-changed', true);
            let outside = 0;
            this.timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 80, () => {
                outside = icon.hover || this.inside() ? 0 : outside + 1;
                if (menu.isOpen && outside < 4 && !this.dock._arrange.drag)
                    return GLib.SOURCE_CONTINUE;
                this.timer = 0;
                this.clear();
                return GLib.SOURCE_REMOVE;
            });
            return GLib.SOURCE_REMOVE;
        });
    }

    clear() {
        if (this.timer) GLib.Source.remove(this.timer);
        this.timer = 0;
        const icon = this.source;
        this.source = null;
        if (icon) icon.disconnect(this.destroyId);
        if (this.menu) {
            const menu = this.menu;
            this.menu = null;
            menu.destroy();
            icon.emit('menu-state-changed', false);
        }
    }

    destroy() {
        this.clear();
        global.stage.disconnect(this.event);
        Main.overview.disconnect(this.overview);
        Main.sessionMode.disconnect(this.mode);
        this.settings.disconnect(this.changed);
    }
}
