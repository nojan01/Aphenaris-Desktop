        const later=(ms,fn)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,ms,()=>{fn();return false;});
        const bg=()=>this.modules.get('background');
        later(1400,()=>Main.overview.hide());
        later(7000,()=>{
            const b=bg(),s=b.settings;
            print('ROTATE START',b.name,b.displays.length,!b.rotation);
            s.set_strv('playlist',['Polarnacht','Aurora','Orbital']);
            s.set_int('interval',1);
            s.set_boolean('rotate',true);
            const start=GLib.get_monotonic_time();
            later(57000,()=>Main.overview.show());
            let began=0,partial=false;
            GLib.timeout_add(GLib.PRIORITY_DEFAULT,50,()=>{
                const elapsed=(GLib.get_monotonic_time()-start)/1000000;
                if(b.previous) {
                    if(!began) began=elapsed;
                    partial ||= b.displays.every(d=>d.view.opacity>20 && d.view.opacity<235);
                }
                if(b.name!=='Aurora'||b.previous) return true;
                print('ROTATE SYNC',b.previews.size>0 && [...b.previews].every(([actor,{source,layer}])=>
                    layer.mapped && source===b.displays.find(d=>d.m.index===actor._monitorIndex).scene.get_first_child()));
                Main.overview.hide();
                print('ROTATE AUTO',began,elapsed-began,partial,b.displays.length);
                if(began>59 && began<62 && Math.abs(elapsed-began-5)<0.4 && partial) print('ROTATE TIME OK');
                s.set_int('fade',0);
                s.set_uint('advance',1);
                print('ROTATE INSTANT',b.name,!b.previous);
                s.set_boolean('shuffle',true);
                const end=b.deadline;
                b.schedule();
                print('ROTATE PRESERVE',end===b.deadline);
                let good=true;
                const sequence=[b.name];
                for(let i=0;i<8;i++){
                    const last=b.name;
                    b.next();
                    sequence.push(b.name);
                    good &&= last!==b.name && b.playlist().includes(b.name);
                }
                for(let j=0;j<9;j+=3)good &&= new Set(sequence.slice(j,j+3)).size===3;
                print('ROTATE RANDOM',good);
                s.set_boolean('rotate',false);
                print('ROTATE FIXED',b.name,!b.rotation,!b.previous);
                return false;
            });
        });
