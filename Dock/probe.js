        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const pointer=global.stage.context.get_backend().get_default_seat().create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        later(1200,()=>{this._settings.set_int("transparency",35);this._settings.set_value("dividers",new GLib.Variant("ai",[2,4]));print("AURORA actors",this._actors.size,this._cache.size);});
        later(1500,()=>Main.overview.hide());
        later(2550,()=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),738,845));
        later(2900,()=>print('AURORA hover',this._icon?.scale_x));
        later(2950,()=>{this._settings.set_int('zoom',53);this._settings.set_int('transparency',53);});
        later(3190,()=>print('AURORA effects',this._icon?.scale_x,[...this._actors.keys()].find(a=>a.has_style_class_name?.('dash-background'))?.opacity));
        later(3200,()=>this._settings.set_int("zoom",60));
        later(3500,()=>{
            const layer=this._icon;
            const [x,y]=layer.get_transformed_position();
            const [w,h]=layer.get_transformed_size();
            print("AURORA max",layer.scale_x,layer.get_parent()===Main.uiGroup && !layer.reactive && y<this._tile.get_transformed_position()[1] && w>0 && h>0);
        });
        later(3600,()=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),700,600));
        later(3950,async()=>{
            print('AURORA leave',this._tile);
            const stream=Gio.File.new_for_path(GLib.get_home_dir()+'/preview.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            await new Shell.Screenshot().screenshot_area(350,740,900,160,stream);
            stream.close(null);
        });
        const move=x=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),x,845);
        const button=pressed=>pointer.notify_button(GLib.get_monotonic_time(),1,pressed?Clutter.ButtonState.PRESSED:Clutter.ButtonState.RELEASED);
        function drag(t,from,to) {
            later(t,()=>move(from));
            later(t+90,()=>button(true));
            later(t+170,()=>move((from+to)/2));
            later(t+280,()=>move(to));
            later(t+370,()=>button(false));
        }
        drag(4100,1025,552);
        drag(4800,1025,701);
        drag(5500,648,935);
        drag(6200,680,877);
        later(6800,()=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),700,600));
        later(7090,async()=>{
            const items=this._arrange.groups[0].items;
            print('ORDER',items.map(i=>i.id+'='+i.box.get_transformed_position()[0]).join(','),this._settings.get_value('dividers').deepUnpack());
            const xs=items.map(i=>this._actors.get(i.box).line?.child.get_transformed_position()[0]??null);
            print('AURORA lines',xs.filter(x=>x!==null).length,[3,4].every(n=>Math.abs(xs[n]-items[n].box.get_transformed_position()[0]-(items[n+1].box.get_transformed_position()[0]-items[n].box.get_transformed_position()[0]+items[n].box.width)/2)<3));
            const stream=Gio.File.new_for_path(GLib.get_home_dir()+'/after.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            await new Shell.Screenshot().screenshot_area(350,740,900,160,stream);
            stream.close(null);
        });
        const keyboard=global.stage.context.get_backend().get_default_seat().create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        let saved;
        later(7300,()=>{saved=this._settings.get_strv('dock-order').join();move(648);});
        later(7400,()=>button(true));
        later(7500,()=>move(945));
        later(7600,()=>{
            for(const state of [Clutter.KeyState.PRESSED,Clutter.KeyState.RELEASED])
                keyboard.notify_keyval(GLib.get_monotonic_time(),Clutter.KEY_Escape,state);
        });
        later(7700,()=>button(false));
        later(7850,()=>{print('ESC',!this._arrange.drag && saved===this._settings.get_strv('dock-order').join());move(574);});
        later(7950,()=>button(true));
        later(8050,()=>button(false));
        later(8300,()=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),700,600));
        later(8600,()=>{print('GRID',Main.overview.visible);Main.overview.hide();});
        later(9250,()=>{
            const entry = [...this._actors.values()].find(s=>s.trashSignal);
            if (entry) entry.info.empty = false;
        });
        later(9500,()=>{
            for (const [icon,s] of this._actors) if (s.trash) print('TRASH',icon.gicon?.to_string());
        });
