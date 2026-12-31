        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const h=()=>this.topBar.history;
        const set=(type,value)=>global.display.get_selection().set_owner(Meta.SelectionType.SELECTION_CLIPBOARD,
            Meta.SelectionSourceMemory.new(type,new GLib.Bytes(new TextEncoder().encode(value))));
        const text=s=>set('text/plain;charset=utf-8',s);
        const check=(name,ok)=>print('CLIP',name,!!ok);
        later(2000,()=>{Main.overview.hide();text('Aphenaris test');});
        const pointer=global.stage.context.get_backend().get_default_seat()
            .create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        later(3000,()=>{
            const b=h().button;
            const [x,y]=b.get_transformed_position();
            pointer.notify_absolute_motion(GLib.get_monotonic_time(),x+b.width/2,y+b.height/2);
        });
        later(3850,()=>{
            const {hint,button}=h();
            check('hover',hint?.mapped && hint.text.length>0 &&
                hint.y>=button.get_transformed_position()[1]+button.height &&
                hint.x>=0 && hint.x+hint.width<=global.stage.width);
        });
        later(4250,()=>check('hideHint',h().button.menu.isOpen && !h().hint));
        later(2400,()=>{check('text',h().items[0]?.label==='Aphenaris test');text('Aphenaris test');});
        later(2800,()=>{check('duplicate',h().items.length===1);set('x-special/gnome-copied-files','cut\nfile:///tmp/test');});
        later(3100,()=>{check('cut',h().items.length===1);set('x-special/gnome-copied-files','copy\nfile:///tmp/test');});
        later(3500,()=>{check('file',h().items[0]?.label.includes('test')&&h().items.length===2);global.display.get_selection().set_owner(Meta.SelectionType.SELECTION_CLIPBOARD,Meta.SelectionSourceMemory.new('image/png',new GLib.Bytes(GLib.base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='))));});
        later(4000,()=>{check('image',h().items[0]?.mime==='image/png');h().button.menu.open();});
        later(4400,()=>{h().search.set_text('Aphenaris');check('search',h().rows._getMenuItems().length===1);h().button.menu.close();});
        later(4700,()=>h().restore(h().items.at(-1)));
        later(5200,()=>{check('restore',h().items[0]?.label==='Aphenaris test');this.control.set_boolean('clipboard-paused',true);text('ignored');});
        later(5700,()=>{check('pause',h().items.length===3);this.control.set_boolean('clipboard-paused',false);text('z'.repeat(270000));});
        later(6200,()=>{check('limit',h().items.length===3);h().clear();check('clear',!h().items.length);});
        later(6500,()=>{this.control.set_boolean('clipboard-history',false);text('ignored');});
        later(7000,()=>check('off',!h().items.length&&!h().button.visible));
        later(7300,()=>{
            this.control.set_boolean('clipboard-history',true);
            const history=h();
            const selection=history.selection;
            history.selection={get_mimetypes:()=>['text/plain','x-kde-passwordManagerHint']};
            try { history.capture(); check('sensitive',!history.pending); }
            finally { history.selection=selection; }
            set('x-special/gnome-copied-files','copy\nfile:///tmp/test');
        });
        let file,image;
        later(7600,()=>{
            file=h().items[0];
            h().restore({icon:'image-x-generic-symbolic',mime:'image/png',
                bytes:new GLib.Bytes(GLib.base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII='))});
        });
        later(7900,()=>{ image=h().items[0]; h().restore(file); });
        later(8200,()=>{
            check('fileRestore',h().items[0]?.mime==='x-special/gnome-copied-files'&&h().items[0].bytes.equal(file.bytes));
            h().restore(image);
        });
        later(8600,()=>{
            check('imageRestore',h().items[0]?.mime==='image/png'&&h().items[0].bytes.equal(image.bytes));
            this.control.set_boolean('clipboard-history',false);
            check('disableClears',!h().items.length);
        });
