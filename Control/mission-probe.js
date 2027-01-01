        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const seat=global.stage.context.get_backend().get_default_seat();
        const mouse=seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const keyboard=seat.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        const move=(x,y)=>mouse.notify_absolute_motion(GLib.get_monotonic_time(),x,y);
        const key=(k,b)=>keyboard.notify_keyval(GLib.get_monotonic_time(),k,b?Clutter.KeyState.PRESSED:Clutter.KeyState.RELEASED);
        const press=b=>mouse.notify_button(GLib.get_monotonic_time(),1,b?Clutter.ButtonState.PRESSED:Clutter.ButtonState.RELEASED);
        let win;
        later(3900,()=>Main.overview.hide());
        const center=a=>{
            const [x,y]=a.get_transformed_position();
            move(x+a.width/2,y+a.height/2);
        };
        const cell=(i,m)=>this.mission.list.get_child_at_index(i).get_child_at_index(m);
        const card=(i,m)=>cell(i,m).get_child_at_index(1).get_first_child();
        later(4800,()=>{
            win=global.display.focus_window;
            key(Clutter.KEY_Super_L,true);key(Clutter.KEY_Alt_L,true);key(Clutter.KEY_m,true);
            key(Clutter.KEY_m,false);key(Clutter.KEY_Alt_L,false);key(Clutter.KEY_Super_L,false);
        });
        later(5500,()=>{
            print('MISSION monitors',Main.layoutManager.monitors.length,'rows',this.mission?.list.get_n_children());
            center(card(0,win.get_monitor()));
        });
        later(5700,()=>press(true));
        later(5900,()=>center(cell(0,win.get_monitor())));
        later(6100,()=>center(cell(1,0)));
        later(6300,()=>center(cell(1,0)));
        later(6600,()=>press(false));
        later(7300,()=>{
            print('MISSION moved',win.get_workspace().index()===1);
            center(card(win.get_workspace().index(),win.get_monitor()));
        });
        later(7500,()=>press(true));
        later(7700,()=>press(false));
        later(8500,()=>print('MISSION activated',!this.mission && global.display.focus_window===win));
        later(8800,()=>this.openMission());
        later(9300,()=>center(card(win.get_workspace().index(),0)));
        later(9500,()=>press(true));
        later(9700,()=>center(cell(win.get_workspace().index(),0)));
        later(9900,()=>center(cell(win.get_workspace().index(),1)));
        later(10100,()=>center(cell(win.get_workspace().index(),1)));
        later(10300,()=>press(false));
        later(11000,()=>{
            print('MISSION monitor',win.get_monitor()===1);
            key(Clutter.KEY_Escape,true);key(Clutter.KEY_Escape,false);
        });
        later(11400,()=>print('MISSION escape',!this.mission));
