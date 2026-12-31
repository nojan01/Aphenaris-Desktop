        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const keys=global.stage.context.get_backend().get_default_seat()
            .create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        function novaKey(){
            const combo=[Clutter.KEY_Super_L,Clutter.KEY_Alt_L,Clutter.KEY_n];
            for(const down of [true,false]){
                for(const k of combo)keys.notify_keyval(GLib.get_monotonic_time(),k,
                    down?Clutter.KeyState.PRESSED:Clutter.KeyState.RELEASED);
                combo.reverse();
            }
        }
        later(4400,()=>{Main.overview.hide();this.control.set_boolean('orbit',true);});
        later(5600,()=>{
            const app=this.modules.get('orbit');
            app._text.grab_key_focus();
            app._loadIndex();
            this.topBar.history.items.unshift({label:'alpha-test',icon:'text-x-generic-symbolic'});
        });
        later(7200,()=>{
            const app=this.modules.get('orbit');
            if(!app._text.has_key_focus())throw Error('Orbit focus missing');
            for(const q of ['=2+3*4','=32 °F in °C','?Atlas','?display','@Demo',':alpha-test','~Sample','!']){
                app._entry.set_text(q);
                if(!app._rows[0]?.btn.accessible_name)throw Error('Missing accessible name');
                console.log('TOOLS '+q+' '+(app._rows.length>0));
            }
            app._open(0);
            console.log('TOOLS confirm '+!!app._confirm);
            app._confirm?.close();
        });
        later(8300,novaKey);
        later(11900,()=>{
            console.log('TOOLS nova '+!!this.novaDialog);
            const content=this.novaDialog?.contentLayout.get_first_child()?.get_children().map(c=>c.text)??[];
            console.log('TOOLS metrics '+content.some(x=>/CPU +\d+ % +RAM +\d+ %/.test(x)));
            console.log('TOOLS updates '+content.some(x=>x.endsWith('    3')));
            this.novaDialog?.close();
        });
