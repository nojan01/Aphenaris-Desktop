        const later=(ms,fn)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,ms,()=>{fn();return GLib.SOURCE_REMOVE;});
        const pointer=global.stage.context.get_backend().get_default_seat().create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const hover=a=>{
            const [x,y]=a.get_transformed_position();
            pointer.notify_absolute_motion(GLib.get_monotonic_time(),x+a.width/2,y+a.height/2);
        };
        let menu,profiles,spaces;
        later(1500,()=>Main.overview.hide());
        later(2100,()=>{
            menu=this.topBar.button.menu;
            spaces=this.topBar.spaces;
            profiles=menu.box.get_children().find(a=>a!==spaces && a.has_style_class_name('vel-spaces-toggle'));
            menu.open();
        });
        later(2600,()=>hover(profiles));
        later(3100,()=>{
            print('FLYOUT profiles',profiles.menu.isOpen && !spaces.menu.isOpen);
            hover(spaces);
        });
        later(3600,()=>{
            print('FLYOUT spaces',spaces.menu.isOpen && !profiles.menu.isOpen);
            hover(spaces.menu.actor);
        });
        later(4100,()=>{
            print('FLYOUT keep',spaces.menu.isOpen);
            hover(profiles);
        });
        later(4600,()=>{
            print('FLYOUT return',profiles.menu.isOpen && !spaces.menu.isOpen);
            hover(spaces);
        });
        later(4660,()=>menu.close());
        later(5100,()=>print('FLYOUT closed',!profiles.menu.isOpen && !spaces.menu.isOpen));
        later(5500,()=>menu.open());
        later(6000,()=>hover(spaces));
        later(6500,()=>{
            const first=spaces.menu.box.get_first_child();
            print('FLYOUT unified',first.label.text.startsWith('Mission Control') &&
                !menu.box.get_children().some(a=>a.label?.text?.startsWith('Mission Control')));
            hover(first);
        });
        later(6900,()=>{
            for(const state of [Clutter.ButtonState.PRESSED,Clutter.ButtonState.RELEASED])
                pointer.notify_button(GLib.get_monotonic_time(),1,state);
        });
        later(7600,()=>{
            print('FLYOUT mission',!!this.mission && !menu.isOpen);
            this.mission?.close();
        });
