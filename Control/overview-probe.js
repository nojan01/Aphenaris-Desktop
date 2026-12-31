        const later=(ms,fn)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,ms,()=>{fn();return false;});
        const bg=()=>this.modules.get('background');
        const check=tag=>{
            const b=bg();
            const valid=[...b.previews].every(([actor,{source,layer}])=>{
                const d=b.displays.find(v=>v.m.index===actor._monitorIndex);
                return source===d?.scene.get_first_child() && layer.mapped && layer.width>0 &&
                    layer.get_last_child().source===source;
            });
            print('SYNC',tag,b.name,b.previews.size,b.displays.length,valid);
            const f=Gio.File.new_for_path(GLib.get_home_dir()+'/'+tag+'.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            new Shell.Screenshot().screenshot_area(0,0,1600,900,f).then(()=>f.close(null));
        };
        later(1400,()=>Main.overview.hide());
        later(6600,()=>Main.overview.show());
        later(7800,()=>check('FIRST'));
        later(8400,()=>{
            const s=bg().settings;
            s.set_int('fade',1);
            s.set_strv('playlist',['Polarnacht','Aurora']);
            s.set_boolean('rotate',true);
            s.set_uint('advance',1);
        });
        later(8900,()=>{
            const b=bg();
            print('SYNC DETAIL',!!b.previous,b.displays.map(d=>d.view.opacity),[...b.previews.values()].map(({layer})=>layer.get_n_children()+'-'+layer.get_last_child().opacity));
            print('SYNC FADE',b.previews.size>0 && [...b.previews.values()].every(({layer})=>
                layer.get_n_children()===2 && layer.get_last_child().opacity>0 && layer.get_last_child().opacity<255));
        });
        later(10200,()=>check('NEXT'));
        later(11000,()=>Main.overview.hide());
        later(12200,()=>print('SYNC CLEAN',bg().previews.size));
        later(12500,()=>{
            const s=bg().settings;
            s.set_boolean('animated',false);
            s.set_int('fade',4);
            s.set_uint('advance',2);
        });
        later(13100,()=>Main.overview.show());
        later(14100,()=>{
            const b=bg();
            const synced=b.previews.size>0 && [...b.previews].every(([actor,{layer}])=>{
                const view=b.displays.find(d=>d.m.index===actor._monitorIndex).view;
                return layer.get_n_children()===2 && layer.get_last_child().opacity===view.opacity &&
                    view.opacity>0 && view.opacity<255;
            });
            print('SYNC REOPEN',synced,!b.timer);
            this.control.set_boolean('background',false);
            print('SYNC OFF',b.previews.size,!b.fade,!b.rotation);
        });
