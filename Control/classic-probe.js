        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const pointer=global.stage.context.get_backend().get_default_seat().create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const dock=()=>this.modules.get('dock');
        const items=()=>dock()._arrange.groups[0].items;
        const center=a=>a.get_transformed_position().map((v,i)=>v+a.get_transformed_size()[i]/2);
        const move=([x,y])=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),x,y);
        const slot=n=>center(items()[n-1].box).map((v,i)=>(v+center(items()[n].box)[i])/2);
        const press=(b,down)=>pointer.notify_button(GLib.get_monotonic_time(),b,down?Clutter.ButtonState.PRESSED:Clutter.ButtonState.RELEASED);
        const grid=()=>items().find(i=>i.id==='vel-grid').tile;
        const menu=()=>dock()._actors.get(grid()).classic;
        later(1500,()=>{
            print('GRID',grid(),grid().toggle_mode);
            dock()._settings.set_boolean('classic-menu',true);
        });
        later(2200,()=>move(center(grid())));
        later(2500,()=>press(1,true));
        later(2650,()=>press(1,false));
        later(3450,()=>{
            const findBar=a=>a.has_style_class_name?.('dash-background')?a:a.get_children().map(findBar).find(Boolean);
            const bar=findBar(dock()._arrange.groups[0].dock);
            const x=a=>a.get_transformed_position()[0];
            print('CLASSIC EDGE',x(bar),x(menu().popup.actor),bar.width,menu().popup.actor.width,Math.abs(x(bar)-x(menu().popup.actor))<=1);
            print('CLASSIC OPEN',menu()?.popup.isOpen,menu()?.apps.length,grid().toggle_mode);
            move(center(menu().buttons.get('All')));
        });
        later(3780,()=>{
            print('CLASSIC HOVER',menu().category,menu().right.get_n_children()===menu().apps.length);
            menu().entry.set_text('AphenarisTestApp');
            print('CLASSIC SEARCH',menu().first?.accessible_name);
        });
        later(3840,()=>move(center(menu().buttons.get('Pinned'))));
        later(4090,()=>print('CLASSIC KEEP',menu().entry.get_text()));
        later(4140,()=>press(1,true));
        later(4210,()=>press(1,false));
        later(4270,()=>move(center(menu().buttons.get('All'))));
        later(4720,()=>{
            for(const column of [menu().left,menu().right]){
                const rows=column.get_children();
                const starts=rows.map(row=>row.get_child().get_last_child().get_transformed_position()[0]);
                print('CLASSIC ALIGNED',starts.length>1 && Math.max(...starts)-Math.min(...starts)<1,starts.slice(0,5));
            }
            print('CLASSIC ALL',menu().category,menu().right.get_n_children());
            menu().entry.set_text('AphenarisTestApp');
        });
        later(4960,()=>{menu().first.connect('clicked',()=>print('CLASSIC CLICK'));move(center(menu().first));});
        later(5020,()=>press(3,true));
        later(5090,()=>press(3,false));
        later(5490,()=>{
            const ctx=menu().context?.menu;
            print('CLASSIC CONTEXT',ctx?.isOpen,ctx?._toggleFavoriteItem.visible,ctx?._actionSection.numMenuItems,menu().popup.isOpen);
            move(center(ctx._actionSection.firstMenuItem));
        });
        later(5630,()=>press(1,true));
        later(5730,()=>press(1,false));
        later(6100,()=>{print('CLASSIC ACTION CLOSED',!menu().popup.isOpen);menu().toggle();menu().entry.set_text('AphenarisTestApp');});
        later(6500,()=>move(center(menu().first)));
        later(6650,()=>press(1,true));
        later(6770,()=>press(1,false));
        const reopen=()=>{
            menu().toggle();
            menu().entry.set_text('AphenarisTestApp');
        };
        later(7400,reopen);
        later(7800,()=>{
            menu().showContext(menu().first,'aphenaris-test.desktop');
            const ctx=menu().context;
            print('CLASSIC NEW',ctx.menu._toggleFavoriteItem.label.text,ctx.desktop.label.text,ctx.uninstall.label.text);
            later(220,()=>move(center(ctx.menu._toggleFavoriteItem)));
        });
        later(8150,()=>press(1,true));
        later(8250,()=>press(1,false));
        later(8750,()=>{
            print('CLASSIC PIN',global.settings.get_strv('favorite-apps').includes('aphenaris-test.desktop'),items().some(i=>i.id==='aphenaris-test.desktop'));
            reopen();
        });
        later(9200,()=>{
            menu().showContext(menu().first,'aphenaris-test.desktop');
            print('CLASSIC REMOVE',menu().context.menu._toggleFavoriteItem.label.text);
            later(220,()=>move(center(menu().context.desktop)));
        });
        later(9550,()=>press(1,true));
        later(9650,()=>press(1,false));
        later(10300,()=>dock()._settings.set_boolean('classic-menu',false));
        later(10900,()=>{print('CLASSIC RESET',!menu(),grid().toggle_mode);move(center(grid()));});
        later(11100,()=>press(1,true));
        later(11250,()=>press(1,false));
        later(12100,()=>print('GRID OPEN',grid().checked));
