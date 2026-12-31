        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const pointer=global.stage.context.get_backend().get_default_seat().create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const dock=()=>this.modules.get('dock');
        const items=()=>dock()._arrange.groups[0].items;
        const center=a=>a.get_transformed_position().map((v,i)=>v+a.get_transformed_size()[i]/2);
        const move=([x,y])=>pointer.notify_absolute_motion(GLib.get_monotonic_time(),x,y);
        const slot=n=>center(items()[n-1].box).map((v,i)=>(v+center(items()[n].box)[i])/2);
        const press=(b,down)=>pointer.notify_button(GLib.get_monotonic_time(),b,down?Clutter.ButtonState.PRESSED:Clutter.ButtonState.RELEASED);
        later(1100,()=>{
            dock()._settings.set_int('zoom',60);
            dock()._settings.set_value('dividers',new GLib.Variant('ai',[2]));
        });
        later(2100,()=>move(center(items()[1].box)));
        later(2450,()=>{print('CONTROL ZOOM',dock()._icon?.scale_x);move(slot(2));});
        later(2650,()=>{
            const grip=items()[1].handle;
            print('CONTROL GRIP',grip.hover,!dock()._icon,center(grip.child),slot(2));
            press(1,true);
        });
        later(2820,()=>move(slot(4)));
        later(3000,()=>press(1,false));
        later(3300,()=>{print('CONTROL MOVED',dock()._settings.get_value('dividers').deepUnpack());move(slot(4));});
        later(3400,()=>press(3,true));
        later(3500,()=>press(3,false));
        later(3800,()=>move(center(items()[3].handle.menu._getMenuItems()[0])));
        later(3960,()=>press(1,true));
        later(4060,()=>press(1,false));
        later(4400,()=>print('CONTROL REMOVED',dock()._settings.get_value('dividers').deepUnpack().length));
        later(1500,()=>Main.overview.hide());
        later(3500,()=>print('CONTROL INIT',this.modules.size,this.modules.get('dock')?._actors.size,this.modules.get('orbit')?._entry.mapped));
        later(9900,async()=>{
            const stream=Gio.File.new_for_path(GLib.get_home_dir()+'/control.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            await new Shell.Screenshot().screenshot_area(180,25,1240,840,stream);
            stream.close(null);
        });
        later(10700,()=>{
            print('CONTROL SCREEN',this.modules.get('background')?.displays.length);
            this.control.set_int('search-width',480);
            for (const key of ['orbit','dock','background']) this.control.set_boolean(key,false);
            print('CONTROL OFF',this.modules.size);
        });
        later(12000,()=>{for(const key of ['dock','orbit','background'])this.control.set_boolean(key,true);});
        later(13800,()=>print('CONTROL ON',this.modules.size,this.modules.get('orbit')?._width,this.modules.get('dock')?._actors.size,this.modules.get('background')?.displays.length));
        const orbit=()=>this.modules.get('orbit');
        later(4600,()=>{
            St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD,'dock-spacer.desktop');
            move(center(orbit()._entry));
        });
        later(4800,()=>press(3,true));
        later(4900,()=>press(3,false));
        later(5300,()=>move(center(orbit()._entry.menu._pasteItem)));
        later(5500,()=>press(1,true));
        later(5600,()=>press(1,false));
        const checkGap=()=>{
            const {_entry,_list,_text}=orbit();
            print('CONTROL SEARCH',_entry.get_text(),_list.visible,_text.has_key_focus(),
                Math.round(_entry.y-_list.get_transformed_position()[1]-_list.height));
        };
        later(6000,()=>{checkGap();orbit()._entry.set_text('a');});
        later(6300,()=>{checkGap();orbit()._entry.set_text('*test');});
        later(6600,()=>{checkGap();orbit()._close();});
        const shell=new Gio.Settings({schema_id:'org.gnome.shell'});
        const fav=shell.get_strv('favorite-apps');
        const added=[fav[0],'chatgpt.desktop',...fav.slice(1)];
        later(14200,()=>{
            dock()._settings.set_strv('dock-order',['vel-grid',...added]);
            dock()._settings.set_value('dividers',new GLib.Variant('ai',[1]));
            shell.set_strv('favorite-apps',added);
        });
        const verifyLayout=()=>{
            const list=items();
            const xs=list.map(i=>center(i.box)[0]);
            const steps=xs.slice(1).map((x,i)=>x-xs[i]);
            print('CONTROL SPACING',Math.max(...steps)-Math.min(...steps)<0.01,steps.join(','));
            print('CONTROL POS',list.map((i,n)=>i.id+'='+xs[n]+'/'+i.box.width).join(' '));
            print('CONTROL LAYOUT',list.some(i=>i.id==='chatgpt.desktop' && i.tile.icon.icon.mapped && i.tile.icon.icon.get_paint_opacity()>0),
                xs.every((x,n)=>Number.isFinite(x)&&(!n || (x-xs[n-1]>=list[n-1].box.width*.8 && x-xs[n-1]<list[n-1].box.width*1.5))),
                Math.abs(center(list[0].handle.child)[0]-slot(1)[0])<=1);
        };
        later(15000,verifyLayout);
        later(15100,()=>move(center(items()[2].box)));
        later(15300,()=>shell.set_strv('favorite-apps',fav));
        later(15800,()=>shell.set_strv('favorite-apps',added));
        later(16100,()=>move([400,400]));
        later(16900,verifyLayout);
        const ui=new Gio.Settings({schema_id:'org.gnome.desktop.interface'});
        later(10030,()=>{
            print('CONTROL DAY',Main.uiGroup.has_style_class_name('vel-day'));
            this.control.set_boolean('appearance',false);
            print('CONTROL ORIGINAL',!Main.uiGroup.has_style_class_name('vel-day'));
            ui.set_string('color-scheme','prefer-dark');
            this.control.set_boolean('appearance',true);
            print('CONTROL NIGHT',Main.uiGroup.has_style_class_name('vel-night'));
        });
        later(12500,async()=>{
            const stream=Gio.File.new_for_path(GLib.get_home_dir()+'/night.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            await new Shell.Screenshot().screenshot_area(180,25,1240,840,stream);
            stream.close(null);
        });
        later(7300,()=>{
            const bar=this.topBar;
            print('TOP BAR',bar.label.text,bar.button.mapped,bar.clock.get_parent()===bar.home);
            this.control.set_string('panel-clock','right');
            print('TOP RIGHT',bar.clock.get_parent()===Main.panel._rightBox);
            this.control.set_string('panel-clock','left');
            print('TOP LEFT',bar.clock.get_parent()===Main.panel._leftBox);
            this.control.set_string('panel-clock','center');
            this.control.set_boolean('panel',false);
            print('TOP ORIGINAL',!Main.panel.statusArea['aphenaris-main'],bar.clock.get_parent()===bar.home);
            this.control.set_boolean('panel',true);
        });
        later(17100,()=>this.topBar.meters.button.menu.open());
        later(17700,async()=>{
            const stream=Gio.File.new_for_path(GLib.get_home_dir()+'/top.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            await new Shell.Screenshot().screenshot_area(0,0,1600,410,stream);
            stream.close(null);
            this.topBar.meters.button.menu.close();
        });
        const baseSettings=()=>this.getSettings('org.gnome.shell.extensions.dash-to-dock');
        let savedOrder;
        later(18100,()=>{
            savedOrder=items().map(i=>i.id).join();
            baseSettings().set_boolean('show-show-apps-button',false);
            baseSettings().set_boolean('show-trash',false);
        });
        later(19300,()=>{
            print('CONTROL HIDDEN',!items().some(i=>i.id==='vel-grid'||i.id.startsWith('location:trash:')));
            baseSettings().set_boolean('show-show-apps-button',true);
            baseSettings().set_boolean('show-trash',true);
        });
        later(20700,()=>print('CONTROL RESTORED',savedOrder===items().map(i=>i.id).join()));
        later(8000,()=>{
            const meters=this.topBar.meters;
            print('METERS OFF',!meters.timer,!meters.button);
            for(const key of ['cpu','ram','up','down']) this.control.set_boolean('panel-'+key,true);
        });
        later(15700,()=>{
            const m=this.topBar.meters;
            print('METERS ON',m.values.size,[...m.values.values()].every(v=>v.data.text!=='–'),[...m.values.values()].map(v=>v.data.text).join(' '));
        });
        later(21300,()=>{
            const m=this.topBar.meters;
            for(const key of ['cpu','ram','up','down']) this.control.set_boolean('panel-'+key,false);
            print('METERS STOP',!m.timer,!m.button,!m.cancel);
        });
