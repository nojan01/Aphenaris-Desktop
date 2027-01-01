        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const check=(name,value)=>print('NOTICE',name,!!value);
        const pointer=global.stage.context.get_backend().get_default_seat()
            .create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        later(1600,()=>{
            Main.overview.hide();
            this.control.set_boolean('panel-cpu',true);
        });
        later(2900,()=>{
            const b=this.topBar.meters.button;
            const [x,y]=b.get_transformed_position();
            pointer.notify_absolute_motion(GLib.get_monotonic_time(),x+b.width/2,y+b.height/2);
        });
        later(3200,()=>{
            for(const state of [Clutter.ButtonState.PRESSED,Clutter.ButtonState.RELEASED])
                pointer.notify_button(GLib.get_monotonic_time(),1,state);
        });
        later(4800,()=>{
            check('launch',GLib.file_test(GLib.get_home_dir()+'/monitor-open',GLib.FileTest.EXISTS));
            const h=this.topBar.notifications;
            h.clear();
            const source=new MessageTray.Source({title:'Example'});
            Main.messageTray.add(source);
            const send=(title,isTransient=false)=>source.addNotification(new MessageTray.Notification({source,title,body:'A test message',isTransient}));
            send('Skip',true);
            check('transient',!h.items.length);
            send('First');
            check('record',h.items[0]?.title==='First');
            h.pause.setToggleState(true);
            send('Skipped');
            check('pause',h.items.length===1);
            h.pause.setToggleState(false);
            for(let i=0;i<32;i++) h.record(source,{title:'Result '+i});
            check('limit',h.items.length===30);
            h.button.menu.open();
            h.search.set_text('result 31');
            check('filter',h.rows._getMenuItems().length===1 && !h.next.visible);
            h.search.set_text('');
            h.render(1);
            check('pages',h.prev.visible && h.next.visible);
            this.control.set_boolean('panel-notifications',false);
            check('clear',!h.items.length && !h.button.visible);
            this.control.set_boolean('panel-notifications',true);
            source.destroy();
            check('cleanup',!h.sources.has(source));
        });
