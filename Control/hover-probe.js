        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const pointer=global.stage.context.get_backend().get_default_seat().create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const dock=()=>this.modules.get('dock');
        const items=()=>dock()._arrange.groups[0].items;
        const center=a=>a.get_transformed_position().map((v,i)=>v+a.get_transformed_size()[i]/2);
        const move=([x,y])=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),x,y);
        const tile=()=>items().find(i=>i.tile.app?.get_id()==='org.gnome.TextEditor.desktop').tile;
        later(4300,()=>Main.overview.hide());
        later(5500,()=>{
            print('HOVER windows',tile().getInterestingWindows().length);
            move(center(tile()));
        });
        later(6700,()=>{
            const menu=dock().preview.menu;
            print('HOVER open',!!menu?.isOpen,tile().hover);
            if(menu)move(center(menu.actor));
        });
        later(7550,()=>{
            print('HOVER keep',!!dock().preview.menu?.isOpen);
            move([20,120]);
        });
        later(8400,()=>print('HOVER closed',!dock().preview.menu));
        later(8550,()=>move(center(tile())));
        later(9300,()=>move(center(dock().preview.menu.actor)));
        later(9500,()=>pointer.notify_button(GLib.get_monotonic_time(),1,Clutter.ButtonState.PRESSED));
        later(9600,()=>pointer.notify_button(GLib.get_monotonic_time(),1,Clutter.ButtonState.RELEASED));
        later(10100,()=>print('HOVER activated',!dock().preview.menu &&
            tile().getInterestingWindows().includes(global.display.focus_window)));
