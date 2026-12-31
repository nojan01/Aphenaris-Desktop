        const initial=['org.gnome.Nautilus.desktop','abmelden.desktop','neustart.desktop','ausschalten.desktop'];
        shell.set_strv('favorite-apps',initial);
        settings.set_strv('dock-order',['vel-grid',...initial]);
        for(const [id,row] of switches) {
            const start=row.active;
            row.active=!start;
            if(shell.get_strv('favorite-apps').includes(id)===start) throw Error(id);
            row.active=start;
        }
        print('CONTROL ACTIONS',switches.size,shell.get_strv('favorite-apps').join()===initial.join());
