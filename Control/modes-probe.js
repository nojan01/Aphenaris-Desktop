        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const keys=global.stage.context.get_backend().get_default_seat()
            .create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        const key=(sym,down)=>keys.notify_keyval(GLib.get_monotonic_time(),sym,
            down?Clutter.KeyState.PRESSED:Clutter.KeyState.RELEASED);
        function select(n) {
            const combo=[Clutter.KEY_Super_L,Clutter.KEY_Alt_L,48+n];
            combo.forEach(k=>key(k,true));
            combo.reverse().forEach(k=>key(k,false));
        }
        later(1500,()=>Main.overview.hide());
        const check=(name,value)=>print('PROFILE',name,!!value);
        later(2400,()=>{
            const dock=this.profileDock;
            check('startupClosed',dock.grip?.mapped && !dock.box.visible);
            dock.rebuild();
            check('rebuiltClosed',!dock.box.visible);
            this.icons.set_int('zoom',37);
            this.control.set_boolean('clipboard-paused',true);
            select(2);
        });
        later(3200,()=>{
            check('work',this.desktopModes.current==='work' && this.control.get_boolean('panel-ram'));
            this.icons.set_int('zoom',24);
            this.control.set_boolean('widget-notes',true);
            this.control.set_string('widget-side','left');
            select(3);
        });
        later(4100,()=>{
            check('private',this.desktopModes.current==='private' && this.icons.get_int('zoom')===37);
            select(4);
        });
        later(4900,()=>{
            check('present',this.desktopModes.current==='present' && !this.control.get_boolean('orbit'));
            select(5);
        });
        later(5700,()=>{
            check('gaming',this.desktopModes.current==='gaming' && this.icons.get_int('zoom')===0);
            select(2);
        });
        later(6600,()=>{
            check('saved',this.icons.get_int('zoom')===24);
            check('widgetsSaved',this.control.get_boolean('widget-notes') && this.control.get_string('widget-side')==='left');
            this.desktopModes.switchTo('work',true);
            check('reset',this.icons.get_int('zoom')===37);
            check('widgetsReset',!this.control.get_boolean('widget-notes') && this.control.get_string('widget-side')==='right');
            select(1);
        });
        later(7500,()=>{
            check('personal',this.desktopModes.current==='personal' && this.control.get_boolean('clipboard-paused'));
            this.control.set_boolean('profile-shortcuts',false);
            select(5);
        });
        later(8200,()=>{
            check('off',this.desktopModes.current==='personal' && !this.shortcuts.some(key=>key.startsWith('aphenaris-profile-')) && this.shortcuts.includes('aphenaris-nova') && this.shortcuts.includes('aphenaris-mission'));
            this.control.set_boolean('profile-shortcuts',true);
            const menu=this.topBar.button.menu;
            menu.open();
            const picker=menu._getMenuItems().find(item=>item.menu && item!==this.topBar.spaces);
            picker.menu.open();
            later(250,()=>{
            const right=picker.menu.actor.get_transformed_position()[0];
            const left=menu.box.get_transformed_position()[0];
            check('side',right>=left+menu.box.width-2);
            this.topBar.spaces.menu.open();
            check('exclusive',!picker.menu.isOpen && this.topBar.spaces.menu.isOpen);
            picker.menu.open();
            const items=picker.menu._getMenuItems();
            check('separators',items.length===9 && items.filter((_,i)=>i%2).every(item=>!item.reactive));
            items[6].activate(null);
            check('menu',this.desktopModes.current==='present');
            menu.close();
            });
        });
        const pointer=global.stage.context.get_backend().get_default_seat()
            .create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const point=(x,y)=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),x,y);
        later(8650,()=>this.control.set_string('profile-edge','right'));
        later(8800,()=>this.desktopModes.rename("work","Büro & Raumfahrt"));
        later(8950,()=>point(1595,450));
        later(9500,()=>{
            const dock=this.profileDock;
            check('edge',dock.box.mapped && dock.box.x>1200);
            check('dockLines',dock.box.get_n_children()===9);
            const button=dock.buttons[1];
            check("renamed",button.accessible_name==="Büro & Raumfahrt" && dock.grip.width===16 && dock.grip.height===120);
            const [x,y]=button.get_transformed_position();
            point(x+30,y+14);
        });
        later(9800,()=>pointer.notify_button(GLib.get_monotonic_time(),1,Clutter.ButtonState.PRESSED));
        later(9900,()=>pointer.notify_button(GLib.get_monotonic_time(),1,Clutter.ButtonState.RELEASED));
        later(10300,()=>{
            check('click',this.desktopModes.current==='work' && !this.profileDock.box.visible);
            this.control.set_string('profile-edge','left');
            point(4,450);
        });
        later(11000,()=>{
            check('left',this.profileDock.box.mapped && this.profileDock.box.x===16);
            this.control.set_string('profile-edge','off');
            check('hidden',!this.profileDock.grip);
            this.desktopModes.rename("work","");
            check("defaultName",this.desktopModes.title("work")===modes[1][1]);
        });
