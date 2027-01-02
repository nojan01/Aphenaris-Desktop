        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const seat=global.stage.context.get_backend().get_default_seat();
        const mouse=seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const keyboard=seat.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        const move=(x,y)=>mouse.notify_absolute_motion(GLib.get_monotonic_time(),x,y);
        const key=(k,b)=>keyboard.notify_keyval(GLib.get_monotonic_time(),k,b?Clutter.KeyState.PRESSED:Clutter.KeyState.RELEASED);
        const press=b=>mouse.notify_button(GLib.get_monotonic_time(),1,b?Clutter.ButtonState.PRESSED:Clutter.ButtonState.RELEASED);
        let win;
        later(3900,()=>Main.overview.hide());
        later(4900,()=>{
            win=global.display.focus_window;
            if(this.monitorSpaces.enabled)win.move_to_monitor(0);
            if(win.get_maximized())win.unmaximize(3);
            win.move_resize_frame(true,300,150,700,460);
        });
        const attempt=(start,x,want)=>{
            later(start,()=>{
                const r=win.get_frame_rect();
                move(r.x+r.width/2,r.y+r.height/2);
            });
            later(start+100,()=>key(Clutter.KEY_Super_L,true));
            later(start+200,()=>press(true));
            later(start+300,()=>move(600,380));
            later(start+450,()=>move(x,400));
            later(start+1400,()=>{
                const page=this.monitorSpaces.enabled?this.monitorSpaces.selected[0]:global.workspace_manager.get_active_workspace_index();
                print('EDGE',x,page,win.get_workspace().index(),!!this.tiling.win,global.get_pointer(),page===want && !!this.tiling.win && win.get_workspace()===global.workspace_manager.get_active_workspace());
                move(710,410);
            });
            later(start+1500,()=>move(730,430));
            later(start+1575,()=>move(750,430));
            later(start+1650,()=>{press(false);key(Clutter.KEY_Super_L,false);});
            later(start+1950,()=>print('DROP',win.get_compositor_private().visible && win.get_workspace()===global.workspace_manager.get_active_workspace(),win.get_frame_rect().x));
        };
        attempt(5500,1599,1);
        attempt(7800,0,0);
