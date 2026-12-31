import GLib from 'gi://GLib';
const path = GLib.build_filenamev([GLib.get_user_config_dir(),'aphenaris','language.json']);
export function preference() {
    try {
        const data = JSON.parse(new TextDecoder().decode(GLib.file_get_contents(path)[1]));
        if (['auto','de','en','custom'].includes(data.language)) return data;
    } catch (_) { /* no saved preference */ }
    return {language:'auto'};
}
