import {WorkspaceBackground} from 'resource:///org/gnome/shell/ui/workspace.js';
import Clutter from 'gi://Clutter';
import IO from 'gi://Gio';
import Cogl from 'gi://Cogl';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {themes,layout} from './layout.js';

const effects=new Map();
// Shaders operate in the approved 3440 x 1440 reference frame. Only texture
// reads are mapped back to the actual PNG. The galaxy has an extra atlas strip.
function effectType(dir,name) {
    if (effects.has(name)) return effects.get(name);
    const [,period,fn]=themes[name];
    const raw=new TextDecoder().decode(dir.get_child(name+'.glsl').load_contents(null)[1]);
    const galaxy=name==='Deep-Space';
    const source=`
        uniform vec4 crop;
        uniform float fraction;
        vec4 readPlate(sampler2D image, vec2 q) {
            ${galaxy ? `if(q.y>=0.9) return texture2D(image,vec2(q.x,fraction+(q.y-.9)*10.*(1.-fraction)));
            q.y/=.9;` : ''}
            vec2 p=clamp((q-crop.xy)/crop.zw,vec2(.0002),vec2(.9998));
            return texture2D(image,vec2(p.x,p.y*fraction));
        }
    `+raw.replaceAll('texture2D(', 'readPlate(');
    const call=name==='Polarnacht' ?
        'vec2 p=waterUV(uv); vec3 rgb=polarLight(readPlate(cogl_sampler0,p).rgb,p);' :
        'vec3 rgb='+fn+'(cogl_sampler0,uv);';
    const code=`vec2 uv=cogl_tex_coord_in[0].xy;
        uv.y/=fraction;
        uv=crop.xy+uv*crop.zw;
        ${galaxy?'uv.y*=.9;':''}
        ${call}
        cogl_color_out.rgb=rgb*cogl_color_in.a;`;
    const type=GObject.registerClass({GTypeName:'AphenarisScreens'+fn+'V1'},class extends Shell.GLSLEffect {
        vfunc_build_pipeline() {
            this.add_glsl_snippet(Cogl.SnippetHook.FRAGMENT,source,code,false);
        }
        uniform(key,values) {
            this.locations ??= {};
            this.locations[key] ??= this.get_uniform_location(key);
            this.set_uniform_float(this.locations[key],values.length,values);
        }
        update(t) {
            const angle=s=>(t%(s*1e6))*2*Math.PI/(s*1e6);
            this.uniform('phase',[angle(period)]);
            if(name==='Orbital') this.uniform('rotation',[angle(120)]);
            this.queue_repaint();
        }
    });
    effects.set(name,type);
    return type;
}

function image(file,width,height) {
    return new St.Widget({width,height,reactive:false,
        style:'background-image:url("'+file.get_uri()+'");background-size:cover;'});
}

export default class Screens extends Extension {
    enable() {
        this.settings=this.getSettings();
        this.previews=new Map();
        this.overviewSignals=['showing','shown'].map(signal=>
            Main.overview.connect(signal,()=>this.queuePreviews()));
        this.overviewSignals.push(Main.overview.connect('hidden',()=>this.clearPreviews()));
        this.workspaceSignal=global.workspace_manager.connect('notify::n-workspaces',()=>this.queuePreviews());
        this.displays=[];
        this.name=null;
        this.target=this.preferred();
        this.deadline=0;
        this.remaining=null;
        const [signature,last,until,...rest]=this.settings.get_strv('rotation-progress');
        const names=this.playlist();
        if(this.settings.get_boolean('rotate') && signature===this.rotationKey() && names.includes(last)) {
            this.target=last;
            this.deadline=Number(until);
            if(rest.every(n=>n!==last && names.includes(n)) && new Set(rest).size===rest.length)
                this.remaining=rest;
        }
        this.monitorSignal=Main.layoutManager.connect('monitors-changed',()=>this.rebuild());
        this.settingSignal=this.settings.connect('changed',(_s,key)=>{
            if(key==='animated') this.motion();
            else if(key==='advance') this.next();
            else if(key==='interval' || key==='shuffle') {
                if(key==='interval') this.deadline=0;
                else this.remaining=null;
                this.schedule();
            }
            else if(key==='refresh') this.rebuild(true);
            else if(key==='rotate' || key==='playlist' || key==='theme') {
                this.remaining=null;
                this.deadline=0;
                if(!this.settings.get_boolean('rotate')) this.settings.reset('rotation-progress');
                const wanted=this.preferred();
                if(wanted!==this.target) {
                    this.target=wanted;
                    this.rebuild();
                } else this.schedule();
            }
        });
        this.rebuild();
    }

    queuePreviews() {
        if(this.previewIdle || !Main.overview.visible) return;
        this.previewIdle=GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE,()=>{
            this.previewIdle=0;
            if(Main.overview.visible) this.syncPreviews();
            return GLib.SOURCE_REMOVE;
        });
    }

    // Reuse the image actor below the shader, including its monitor-specific
    // crop. A clone shares the texture and never runs a second shader.
    syncPreviews() {
        const visit=actor=>{
            if(!(actor instanceof WorkspaceBackground)) {
                for(const child of actor.get_children()) visit(child);
                return;
            }
            const d=this.displays.find(item=>item.m.index===actor._monitorIndex);
            if(!d || !actor._backgroundGroup) return;
            const source=d.scene.get_first_child();
            const old=this.previews.get(actor);
            const outgoing=this.previous?.find(item=>item.m.index===actor._monitorIndex);
            if(old?.source===source && old.outgoing===outgoing) return;
            old?.layer.destroy();
            const layer=new Clutter.Actor({clip_to_allocation:true,reactive:false,
                x_expand:true,y_expand:true,
                min_width:0,min_height:0,natural_width:0,natural_height:0});
            const clone=new Clutter.Clone({source,x:d.l.x,y:d.l.y,
                width:d.l.width,height:d.l.height,reactive:false});
            if(outgoing) {
                const {x,y,width,height}=outgoing.l;
                layer.add_child(new Clutter.Clone({source:outgoing.scene.get_first_child(),
                    x,y,width,height,reactive:false}));
                d.view.bind_property('opacity',clone,'opacity',GObject.BindingFlags.SYNC_CREATE);
            }
            layer.add_child(clone);
            // The desktop-sized clones must never dictate the workspace's
            // preferred width. Fit them to Mutter's allocated background.
            layer.connect('notify::allocation',()=>{
                if(!layer.width || !layer.height) return;
                const sx=layer.width/d.m.width;
                const sy=layer.height/d.m.height;
                for(const child of layer.get_children()) {
                    child.set_scale(sx,sy);
                    child.set_translation(child.x*(sx-1),child.y*(sy-1),0);
                }
            });
            actor._backgroundGroup.add_child(layer);
            this.previews.set(actor,{source,layer,outgoing});
            layer.connect('destroy',()=>this.previews.delete(actor));
        };
        visit(Main.layoutManager.overviewGroup);
    }

    clearPreviews() {
        if(this.previewIdle) GLib.Source.remove(this.previewIdle);
        this.previewIdle=0;
        for(const {layer} of this.previews.values()) layer.destroy();
        this.previews.clear();
    }

    playlist() {
        const selected=this.settings.get_strv('playlist');
        return Object.keys(themes).filter(n=>selected.includes(n));
    }

    preferred() {
        const fixed=this.settings.get_string('theme');
        const names=this.playlist();
        if(!this.settings.get_boolean('rotate') || !names.length) return fixed;
        const current=this.target ?? fixed;
        return names.includes(current) ? current : names[0];
    }

    cancelSchedule() {
        if(this.rotation) GLib.Source.remove(this.rotation);
        this.rotation=0;
    }

    rotationKey() {
        return [this.settings.get_boolean('shuffle'),this.settings.get_int('interval'),...this.playlist()].join('|');
    }

    schedule() {
        this.cancelSchedule();
        if(this.worker || this.previous || !this.settings.get_boolean('rotate') || this.playlist().length<2) return;
        const interval=this.settings.get_int('interval')*60000;
        const now=Date.now();
        // Keep elapsed time across display rebuilds. After a long break advance only once.
        if(!Number.isFinite(this.deadline) || this.deadline<=0 || this.deadline>now+interval)
            this.deadline=now+interval;
        this.remaining ??= this.playlist().filter(n=>n!==this.name);
        this.settings.set_strv('rotation-progress',[this.rotationKey(),this.name,String(this.deadline),...this.remaining]);
        this.rotation=GLib.timeout_add(GLib.PRIORITY_DEFAULT,Math.max(1,this.deadline-now),()=>{
            this.rotation=0;
            this.next();
            return GLib.SOURCE_REMOVE;
        });
    }

    next() {
        const names=this.playlist();
        if(!this.settings.get_boolean('rotate') || names.length<2 || this.worker || this.previous) return;
        if(this.settings.get_boolean('shuffle')) {
            // At a round boundary keep the previous wallpaper eligible later in the new round.
            if(!this.remaining?.length) this.remaining=[...names];
            const candidates=this.remaining.filter(n=>n!==this.name);
            this.target=candidates[Math.floor(Math.random()*candidates.length)];
        } else {
            this.target=names[(names.indexOf(this.name)+1)%names.length];
        }
        this.deadline=0;
        this.rebuild();
    }

    // Keep the current actors until every new size has passed verification.
    rebuild(force=false) {
        this.cancelSchedule();
        this.refreshRequested ||= force;
        if(this.worker) {
            this.pending=true;
            return;
        }
        const name=this.target;
        const plans=Main.layoutManager.monitors.map(m=>({
            m,l:layout(name,m,global.display.get_monitor_scale(m.index))
        }));
        if(!plans.length) return;
        const sizes=[...new Set(plans.map(d=>d.l.size))];
        // The helper verifies every motif for each resolution in one pass.
        if(!this.refreshRequested && plans.every(plan=>{
            const size=plan.l.size;
            const dir=this.cacheDirs?.[size];
            if(!dir) return false;
            plan.file=IO.File.new_for_path(dir).get_child(name+'-'+size+'.png');
            return plan.file.query_exists(null);
        })) {
            this.showImages(name,plans);
            return;
        }
        const args=['/usr/bin/python3','-I',this.dir.get_child('cache.py').get_path()];
        if(this.refreshRequested) args.push('--refresh');
        this.refreshRequested=false;
        try {
            const flags=IO.SubprocessFlags.STDOUT_PIPE | IO.SubprocessFlags.STDERR_PIPE;
            this.worker=IO.Subprocess.new([...args,...sizes],flags);
            this.worker.communicate_utf8_async(null,null,(worker,res)=>{
                if(this.worker!==worker) return;
                this.worker=null;
                if(this.pending) {
                    this.pending=false;
                    this.rebuild();
                    return;
                }
                try {
                    const [,out,err]=worker.communicate_utf8_finish(res);
                    if(!worker.get_successful()) throw Error(err.trim() || 'Bilder konnten nicht erstellt werden.');
                    const dirs=JSON.parse(out);
                    this.cacheDirs=dirs;
                    for(const plan of plans) {
                        const size=plan.l.size;
                        plan.file=IO.File.new_for_path(dirs[size]).get_child(name+'-'+size+'.png');
                    }
                    this.showImages(name,plans);
                } catch(error) {
                    this.failed(error);
                }
            });
        } catch(error) {
            this.failed(error);
        }
    }

    failed(error) {
        this.deadline=0;
        this.target=this.name ?? this.settings.get_string('theme');
        this.schedule();
        console.error(error);
        Main.notifyError('Aphenaris · Hintergründe',
            'Bilder konnten nicht geladen werden. '+error.message.slice(-240));
    }

    showImages(name,plans) {
        this.finishFade();
        const duration=this.name && name!==this.name &&
            this.displays.length===plans.length && !Main.sessionMode.isLocked && St.Settings.get().enable_animations ?
            this.settings.get_int('fade')*1000 : 0;
        if(duration) {
            // Freeze the outgoing shader, retaining its exact last frame.
            if(this.timer) GLib.Source.remove(this.timer);
            this.timer=0;
            this.previous=this.displays;
            this.displays=[];
        } else this.clear();
        if(name!==this.name && this.name) this.deadline=0;
        this.name=name;
        if(this.remaining) this.remaining=this.remaining.filter(n=>n!==name);
        for(const {m,l,file} of plans) {
            const view=new St.Widget({x:m.x,y:m.y,width:m.width,height:m.height,clip_to_allocation:true,reactive:false});
            const scene=new St.Widget({x:l.x,y:l.y,width:l.width,height:l.height,reactive:false});
            scene.add_child(image(file,l.width,l.height));
            view.add_child(scene);
            if(duration) view.opacity=0;
            Main.layoutManager._backgroundGroup.add_child(view);
            this.displays.push({m,l,scene,view});
        }
        this.motion();
        this.queuePreviews();
        if(!duration) {
            this.schedule();
            return;
        }
        // Only the incoming wallpaper changes opacity. The old one stays opaque.
        // A hidden desktop actor skips implicit easing while Activities is
        // open. Drive both views and all monitors from the stage frame clock.
        const fade=new Clutter.Timeline({actor:global.stage,duration});
        this.fade=fade;
        fade.set_progress_mode(Clutter.AnimationMode.EASE_IN_OUT_SINE);
        fade.connect('new-frame',()=>{
            const opacity=Math.round(255*fade.get_progress());
            for(const {view} of this.displays) view.opacity=opacity;
        });
        fade.connect('completed',()=>{
            if(this.fade!==fade) return;
            this.finishFade();
            this.schedule();
        });
        fade.start();
    }

    finishFade() {
        const old=this.previous;
        if(!old) return;
        this.previous=null;
        const fade=this.fade;
        this.fade=null;
        fade?.stop();
        for(const {view} of this.displays) {
            view.opacity=255;
        }
        for(const {view} of old) view.destroy();
        this.queuePreviews();
    }

    stop() {
        if(this.timer) GLib.Source.remove(this.timer);
        this.timer=0;
        for(const d of this.displays) {
            if(d.fx) d.scene.remove_effect(d.fx);
            d.strip?.destroy();
            d.fx=d.strip=null;
            d.scene.height=d.l.height;
        }
    }

    motion() {
        this.stop();
        if(!this.settings.get_boolean('animated') || !this.displays.length) return;
        const Effect=effectType(this.dir,this.name);
        for(const d of this.displays) {
            const {scene,l}=d;
            if(this.name==='Deep-Space') {
                const h=Math.round(l.width*160/3440);
                scene.height=l.height+h;
                d.strip=new St.Widget({y:l.height,width:l.width,height:h,clip_to_allocation:true});
                const atlas=image(this.dir.get_child('atlas.png'),l.width,h*10);
                atlas.y=-9*h;
                d.strip.add_child(atlas);
                scene.add_child(d.strip);
            }
            d.fx=new Effect();
            scene.add_effect(d.fx);
            d.fx.uniform('crop',l.transform);
            d.fx.uniform('fraction',[l.height/scene.height]);
            d.fx.update(GLib.get_monotonic_time());
        }
        this.timer=GLib.timeout_add(GLib.PRIORITY_DEFAULT,83,()=>{
            if(!Main.sessionMode.isLocked && !Main.overview.visible) {
                const t=GLib.get_monotonic_time();
                for(const d of this.displays)
                    if(d.view.mapped && !this.covered(d.m.index)) d.fx.update(t);
            }
            return GLib.SOURCE_CONTINUE;
        });
    }

    covered(index) {
        if(global.display.get_monitor_in_fullscreen(index)) return true;
        const area=Main.layoutManager.getWorkAreaForMonitor(index);
        return global.workspace_manager.get_active_workspace().list_windows().some(win=>{
            if(win.get_window_type()!==Meta.WindowType.NORMAL || win.skip_taskbar ||
                win.minimized || !win.showing_on_its_workspace() ||
                win.get_gtk_application_id()==='com.rastersoft.ding' ||
                win.get_wm_class()==='com.rastersoft.ding' ||
                /^(Desktop Icons [0-9]+$|@!-?[0-9]+,-?[0-9]+;BDHF$)/.test(win.get_title()??'')) return false;
            const actor=win.get_compositor_private();
            if(!actor?.mapped || actor.opacity!==255) return false;
            const r=win.get_frame_rect();
            return r.x<=area.x && r.y<=area.y && r.x+r.width>=area.x+area.width &&
                r.y+r.height>=area.y+area.height;
        });
    }

    clear() {
        this.clearPreviews();
        this.stop();
        for(const d of this.displays) d.view.destroy();
        this.displays=[];
    }

    disable() {
        for(const id of this.overviewSignals) Main.overview.disconnect(id);
        global.workspace_manager.disconnect(this.workspaceSignal);
        Main.layoutManager.disconnect(this.monitorSignal);
        this.settings.disconnect(this.settingSignal);
        this.cancelSchedule();
        this.finishFade();
        this.cacheDirs=this.target=null;
        this.clear();
        // The helper may finish writing a verified cache after shell teardown.
        // Its callback cannot publish into a later session.
        this.worker=null;
        this.pending=this.refreshRequested=false;
        this.settings=null;
    }
}
