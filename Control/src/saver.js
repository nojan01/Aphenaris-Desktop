// SPDX-License-Identifier: GPL-2.0-or-later
// © 2026 N. Jander
import {effectType} from './screens.js';
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

// A visual overlay only. GNOME owns locking, blanking and power management.
export class Saver {
    constructor(settings, dir) {
        this.settings = settings;
        this.ui = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        this.dir = dir;
        this.image = dir.get_child('atlas.png').get_uri();
        this.ship = dir.get_child('observatory.png').get_uri();
        this.monitor = global.backend.get_core_idle_monitor();
        this.generation = 0;
        this.mode = Main.sessionMode.connect('updated', () => this.hide());
        this.layout = Main.layoutManager.connect('monitors-changed', () => this.hide());
        // Subscribe to changes made by the standalone preferences process.
        this.settings.get_string("saver-preview");
        this.settings.get_int("saver-minutes");
        this.changed = settings.connect('changed', (_, key) => {
            if (key === 'saver-preview') {
                this.hide();
                this.show(true);
            } else if (key.startsWith('saver-'))
                this.arm();
        });
        this.arm();
    }

    arm() {
        this.hide();
        if (this.watch)
            this.monitor.remove_watch(this.watch);
        this.watch = 0;
        if (!this.settings.get_boolean('saver-enabled'))
            return;
        const ms = this.settings.get_int('saver-minutes') * 60000;
        this.watch = this.monitor.add_idle_watch(ms, () => this.checkIdle(ms));
    }

    checkIdle(ms) {
        const generation = this.generation;
        // Respect presentation/video players inhibiting idle (flag 8).
        Gio.DBus.session.call('org.gnome.SessionManager', '/org/gnome/SessionManager',
            'org.gnome.SessionManager', 'IsInhibited', new GLib.Variant('(u)', [8]),
            new GLib.VariantType('(b)'), Gio.DBusCallFlags.NONE, 1500, null,
            (bus, result) => {
                try {
                    const [inhibited] = bus.call_finish(result).deepUnpack();
                    if (!inhibited && generation === this.generation &&
                        this.monitor.get_idletime() >= ms)
                        this.show(false);
                } catch (error) {
                    console.debug('Aphenaris saver: ' + error.message);
                }
            });
    }

    show(preview) {
        if (this.layer || Main.sessionMode.currentMode !== 'user' ||
            Main.screenShield?.locked || !Main.layoutManager.monitors.length)
            return;
        this.layer = new Clutter.Actor({reactive: true});
        Main.uiGroup.add_child(this.layer);
        this.layer.set_size(global.stage.width, global.stage.height);
        this.input = global.stage.connect('captured-event', (_, event) => {
            if ([Clutter.EventType.KEY_PRESS, Clutter.EventType.BUTTON_PRESS,
                Clutter.EventType.TOUCH_BEGIN, Clutter.EventType.MOTION,
                Clutter.EventType.SCROLL].includes(event.type())) {
                this.hide();
                return Clutter.EVENT_STOP;
            }
            return Clutter.EVENT_PROPAGATE;
        });
        this.active = this.monitor.add_user_active_watch(() => {
            this.active = 0;
            this.hide();
        });
        const Effect = effectType(this.dir, 'Deep-Space');
        this.fleet = [];
        for (const {x, y, width, height} of Main.layoutManager.monitors) {
            const view = new St.Widget({x, y, width, height, clip_to_allocation: true,
                style: 'background-color: #050715;'});
            this.layer.add_child(view);
            // The final tenth of the atlas is a sampling strip, outside the visible sky.
            // Six logical pixels of overscan keep the texture and atlas seam offscreen.
            const scale = Math.max((width + 12) / 3440, (height + 12) / 1440);
            const sky = new St.Widget({width: 3440 * scale, height: 1600 * scale,
                x: Math.max(width + 6 - 3440 * scale, Math.min(-6, width * .58 - 2223 * scale)),
                y: (height - 1440 * scale) / 2,
                style: `background-image: url("${this.image}"); background-size: cover;`});
            view.add_child(sky);
            const fx = new Effect();
            sky.add_effect(fx);
            fx.uniform('crop', [0, 0, 1, 1]);
            fx.uniform('fraction', [.9]);
            fx.uniform('saverMode', [1]);
            const w = Math.min(width * .55, Math.max(300, width * .21), height * .65);
            const h = w * 2 / 3;
            const ship = new St.Widget({width: w, height: h,
                style: `background-image: url("${this.ship}"); background-size: contain;`});
            view.add_child(ship);
            const clock = new St.DrawingArea({width: w, height: h});
            ship.add_child(clock);
            clock.digits = shipTime(GLib.DateTime.new_now_local(), this.ui.get_string('clock-format'));
            clock.connect('repaint', drawDigits);
            this.fleet.push({sky, fx, ship, clock, width, height, w, h});
        }
        const start = GLib.get_monotonic_time();
        // Move at the compositor's frame rate. The expensive galaxy shader
        // keeps its own 12 Hz cadence, independent of the monitor refresh rate.
        const fly = now => {
            const t = (now - start) / 1e6;
            const flight = t / 75 + .28;
            const lane = Math.floor(flight);
            const u = flight - lane;
            const altitude = .5 + .32 * Math.sin(2.4 * lane + 3.6 * u + .9);
            for (const {ship, width, height, w, h} of this.fleet) {
                ship.translation_x = (width + w) * u - w;
                ship.translation_y = (height - h) * altitude;
            }
        };
        let minute = '';
        let nextSky = start;
        const tick = now => {
            fly(now);
            if (now < nextSky) return;
            // Keep the sky on the ship's frame clock. Skip missed frames
            // without losing phase or rendering a burst after a stall.
            const interval = 1e6 / 12;
            nextSky += (1 + Math.floor((now - nextSky) / interval)) * interval;
            const t = (now - start) / 1e6;
            const time = shipTime(GLib.DateTime.new_now_local(), this.ui.get_string('clock-format'));
            for (const {sky, fx, clock} of this.fleet) {
                sky.translation_x = 5 * Math.sin(t * 2 * Math.PI / 71);
                sky.translation_y = 4 * Math.sin(t * 2 * Math.PI / 97);
                fx.update(now);
                if (time !== minute) {
                    clock.digits = time;
                    clock.queue_repaint();
                }
            }
            minute = time;
        };
        tick(start);
        this.flight = new Clutter.Timeline({actor: this.layer, duration: 60000, repeat_count: -1});
        this.flight.connect('new-frame', () => tick(GLib.get_monotonic_time()));
        this.flight.start();
        const cursor = global.backend.get_cursor_tracker();
        this.cursorWasVisible = cursor.get_pointer_visible();
        this.cursorWatch = cursor.connect('visibility-changed', () => {
            if (cursor.get_pointer_visible())
                cursor.set_pointer_visible(false);
        });
        cursor.set_pointer_visible(false);
        if (preview)
            this.end = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 12, () => {
                this.end = 0;
                this.hide();
                return GLib.SOURCE_REMOVE;
            });
    }

    hide() {
        this.generation++;
        if (this.cursorWatch) {
            const cursor = global.backend.get_cursor_tracker();
            cursor.disconnect(this.cursorWatch);
            this.cursorWatch = 0;
            if (this.cursorWasVisible)
                cursor.set_pointer_visible(true);
        }
        if (this.input) global.stage.disconnect(this.input);
        if (this.active) this.monitor.remove_watch(this.active);
        this.flight?.stop();
        this.flight = null;
        if (this.end) GLib.Source.remove(this.end);
        this.input = this.active = this.end = 0;
        this.layer?.destroy();
        this.layer = null;
        this.fleet = [];
    }

    destroy() {
        this.hide();
        if (this.watch) this.monitor.remove_watch(this.watch);
        Main.sessionMode.disconnect(this.mode);
        Main.layoutManager.disconnect(this.layout);
        this.settings.disconnect(this.changed);
    }
}

function shipTime(now, format) {
    if (format !== '12h') return now.format('%H%M');
    return now.format('%I%M') + (now.get_hour() < 12 ? 'AM' : 'PM');
}

// Seven-segment display, drawn in the ship's own coordinate system.
function drawDigits(area) {
    const cr = area.get_context();
    const [w, h] = area.get_surface_size();
    // Align the display with the inset glass on the 1536 × 1024 hull.
    cr.scale(w / 1536, h / 1024);
    cr.translate(857, 522);
    cr.scale(3.35, 2.45);
    cr.translate(-334.5, -107.5);
    cr.setSourceRGB(.57, 1, 1);
    const masks = [63, 6, 91, 79, 102, 109, 125, 7, 127, 111];
    const segments = [[2,0,17,4],[17,3,4,15],[17,21,4,15],[2,35,17,4],
        [0,21,4,15],[0,3,4,15],[2,17.5,17,4]];
    if (area.digits.length === 6) {
        // Fit a stacked AM/PM indicator in the original glass.
        cr.translate(274, 0);
        cr.scale(.81, 1);
        cr.translate(-274, 0);
        cr.setLineWidth(3);
        cr.moveTo(407, 105);
        cr.lineTo(407, 90);
        cr.lineTo(420, 90);
        cr.lineTo(420, area.digits[4] === 'A' ? 105 : 98);
        cr.moveTo(420, 98);
        cr.lineTo(407, 98);
        cr.moveTo(407, 126);
        cr.lineTo(407, 111);
        cr.lineTo(414, 119);
        cr.lineTo(421, 111);
        cr.lineTo(421, 126);
        cr.stroke();
    }
    for (const [i, digit] of [...area.digits.slice(0,4)].entries()) {
        const x = [274, 304, 344, 374][i];
        segments.forEach(([dx,dy,a,b], bit) => {
            if (masks[Number(digit)] & (1 << bit))
                cr.rectangle(x + dx, 88 + dy, a, b);
        });
    }
    cr.rectangle(332, 99, 5, 5);
    cr.rectangle(332, 113, 5, 5);
    cr.fill();
    cr.$dispose();
}
