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
            if(win.get_maximized())win.unmaximize(3);
            win.move_resize_frame(true,300,150,700,460);
        });
        const drag=(start,x,y,kind)=>{
            later(start,()=>{
                const r=win.get_frame_rect();
                move(r.x+r.width/2,r.y+r.height/2);
            });
            later(start+100,()=>key(Clutter.KEY_Super_L,true));
            later(start+200,()=>press(true));
            later(start+320,()=>move(250,160));
            if(kind==='free')later(start+440,()=>key(Clutter.KEY_Shift_L,true));
            later(start+600,()=>move(x,y));
            later(start+880,()=>{
                print('TILE preview',kind,!!this.tiling.win,JSON.stringify(this.tiling.rect));
                if(kind==='cancel')key(Clutter.KEY_Escape,true);
                else press(false);
            });
            later(start+980,()=>{
                if(kind==='cancel'){ key(Clutter.KEY_Escape,false); press(false); }
                if(kind==='free')key(Clutter.KEY_Shift_L,false);
                key(Clutter.KEY_Super_L,false);
            });
            later(start+1500,()=>{
                const r=win.get_frame_rect(),a=Main.layoutManager.getWorkAreaForMonitor(0);
                const w=Math.floor(a.width/2),h=Math.floor(a.height/2);
                const expected=kind==='cancel'||kind==='free'?[250,160,770,510]:kind==='half'?[a.x,a.y,w,a.height]:
                    kind==='corner'?[a.x,a.y,w,h]:[a.x+w,a.y+h,a.width-w,a.height-h];
                const actual=[r.x,r.y,r.width,r.height];
                print('TILE result',kind,actual.every((v,i)=>Math.abs(v-expected[i])<=1),actual,expected);
            });
        }
        drag(5500,0,450,'half');
        drag(7400,0,0,'corner');
        drag(9300,1599,899,'opposite');
        drag(11200,1020,670,'free');
        drag(13100,0,0,'cancel');
