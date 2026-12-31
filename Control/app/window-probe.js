    GLib.timeout_add(GLib.PRIORITY_DEFAULT,900,()=>{
        function inspect(w) {
            if(w instanceof Gtk.WindowControls || w instanceof Adw.HeaderBar || w.has_css_class('titlebutton') || w.has_css_class('close') || w.has_css_class('minimize') || w.has_css_class('maximize'))
                print("TITLE",w.get_css_name(),w.get_css_classes(),w.decoration_layout,w.visible,w.get_mapped(),w.get_width());
            for(let c=w.get_first_child();c;c=c.get_next_sibling())inspect(c);
        }
        print("LAYOUT",Gtk.Settings.get_default().gtk_decoration_layout,window.resizable,window.modal,window.transient_for);
        inspect(window);
        const row=window.testPulsar;
        function fullLabel(widget) {
            if(widget instanceof Gtk.Label && widget.label===row.subtitle && widget.get_mapped()
                && !widget.get_layout().is_ellipsized())return true;
            for(let child=widget.get_first_child();child;child=child.get_next_sibling())
                if(fullLabel(child))return true;
            return false;
        }
        print("PULSAR FULL",row.selected===2 && row.use_subtitle && fullLabel(row),row.subtitle);
        return false;
    });
