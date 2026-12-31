import Gio from 'gi://Gio';
import Gettext from 'gettext';

const dir=Gio.File.new_for_uri(import.meta.url).get_parent();
const source=Gio.SettingsSchemaSource.new_from_directory(
    dir.get_child('schemas').get_path(),Gio.SettingsSchemaSource.get_default(),false);
Gettext.bindtextdomain('dashtodock',dir.get_child('locale').get_path());
export const gettext=text=>Gettext.dgettext('dashtodock',text);

export class ExtensionPreferences {
    path=dir.get_path();
    metadata={'gettext-domain':'dashtodock'};
    getSettings(id='org.gnome.shell.extensions.aphenaris-dock') {
        return Gio.Settings.new_full(source.lookup(id,true),null,null);
    }
}
