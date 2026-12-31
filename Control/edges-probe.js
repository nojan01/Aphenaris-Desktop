        const later=(ms,fn)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,ms,()=>{fn();return false;});
        const bg=()=>this.modules.get('background');
        const snap=tag=>{
            for(const [a,{layer}] of bg()?.previews??[]){
                print('EDGE',tag,...[a.get_parent(),a,a._backgroundGroup,layer].map(w=>[w.width,w.height,...w.get_transformed_position(),...w.get_transformed_size()].map(Math.round).join(',')));
            }
            const f=Gio.File.new_for_path(GLib.get_home_dir()+'/'+tag+'.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            new Shell.Screenshot().screenshot_area(0,0,1600,900,f).then(()=>f.close(null));
        };
        later(1400,()=>Main.overview.hide());
        later(5800,()=>Main.overview.show());
        later(7100,()=>snap('ON'));
        const pointer=global.stage.context.get_backend().get_default_seat().create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const click=x=>{
            pointer.notify_absolute_motion(GLib.get_monotonic_time(),x,440);
            for(const state of [Clutter.ButtonState.PRESSED,Clutter.ButtonState.RELEASED])
                pointer.notify_button(GLib.get_monotonic_time(),1,state);
        };
        const index=()=>global.workspace_manager.get_active_workspace_index();
        later(7600,()=>click(1570));
        later(8650,()=>{
            print('EDGE RIGHT',index());
            if(!Main.overview.visible) Main.overview.show();
        });
        later(9700,()=>snap('MIDDLE'));
        later(10200,()=>click(30));
        later(11300,()=>print('EDGE LEFT',index()));
