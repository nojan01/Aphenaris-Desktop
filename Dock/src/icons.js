const aliases = {
    'com.tmog.taskmanager':'tmog-task-manager','task manager tmog':'tmog-task-manager',
    'org.gnome.nautilus':'files', 'org.gnome.terminal':'terminal', 'org.gnome.settings':'gnome-control-center',
    'org.gnome.texteditor':'gnome-text-editor', 'org.gnome.evolution':'evolution',
    'org.gnome.screenshot':'screenshot', 'github copilot':'copilot', 'libreoffice-startcenter':'libreoffice',
    'abmelden':'logout', 'neustart':'restart', 'ausschalten':'shutdown', 'firefox':'firefox-esr',
    'org.mozilla.firefox':'firefox-esr', 'org.gnome.disks':'gnome-disk-utility',
    'org.gnome.diskutility':'gnome-disk-utility','org.gnome.systemmonitor':'gnome-system-monitor',
    'org.gnome.fileroller':'file-roller','org.gnome.simple-scan':'simple-scan',
    'org.gnome.fontviewer':'gnome-font-viewer','org.gnome.tweaks':'gnome-tweaks',
    'org.gnome.baobab':'baobab','org.gnome.loupe':'loupe','org.gnome.evince':'evince',
    'org.gnome.seahorse.application':'seahorse','org.gnome.totem':'totem','org.gnome.eog':'eog',
    'org.gnome.gedit':'gedit','vlc':'org.videolan.VLC','steam':'steam-installer',
    'org.gimp.gimp':'gimp','org.inkscape.inkscape':'inkscape','org.keepassxc.keepassxc':'keepassxc-full',
    'org.remmina.remmina':'remmina','org.mozilla.thunderbird':'thunderbird','org.chromium.chromium':'chromium',
    'org.qbittorrent.qbittorrent':'qbittorrent','org.kde.spectacle':'kde-spectacle','org.kde.kdeconnect.app':'kdeconnect',
};
export function candidates(id) {
    const name = id.replace(/\.desktop$/i,'');
    const key = name.toLowerCase();
    return [aliases[key],name,key,key.replace(/^org\.gnome\./,'gnome-'),key.replace(/^org\.kde\./,'')];
}
