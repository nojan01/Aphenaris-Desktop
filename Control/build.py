#!/usr/bin/env python3
from pathlib import Path
from appearance import generate
import re, json
import tempfile, hashlib, subprocess, shutil, zipfile, os
here=Path(__file__).resolve().parent
project=Path(os.environ.get('PROJECT',here.parent))
dock=here.parent/'Dock'
orbit=project/'Orbit'/'src'
deb=here/'gnome-shell-extension-dashtodock_100-2_all.deb'
assert hashlib.sha256(deb.read_bytes()).hexdigest()=='6783985ebf8491583c230a9741e273a11131327233378a0711f736a6603faec5'
def edited(src,dst,*pairs):
    text=src.read_text()
    for before,after in pairs:
        assert before in text,before
        text=text.replace(before,after)
    dst.write_text('// Aphenaris 2026-12-29 · Integration in Aphenaris Control\n'+text)
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    share=root/'deb/usr/share'
    out=root/'control@aphenaris.local'
    subprocess.run(['dpkg-deb','-x',deb,root/'deb'],check=True)
    shutil.copytree(share/'gnome-shell/extensions/dash-to-dock@micxgx.gmail.com',out)
    shutil.copytree(share/'locale',out/'locale')
    shutil.copytree(share/'glib-2.0/schemas',out/'schemas')
    shutil.copy(share/'doc/gnome-shell-extension-dashtodock/copyright',out)
    shutil.copy('/usr/share/common-licenses/GPL-2',out)
    shutil.copy(here/'HINWEISE.md',out)
    shutil.copy(project/'LICENSE',out/'Aphenaris-LICENSE.txt')
    shutil.copy(project/'LICENSES/CC-BY-4.0.txt',out)
    edited(out/'prefs.js',out/'dockPrefs.js',('const DockSettings =','export const DockSettings ='),
           ('rootWindow.set_default_size(-1, 850);','// Window size is set by Control.'),
           ('`${this._extensionPreferences.metadata.version}`',"'100-2'"))
    # Keep the segmented indicator centered as a group, including multiple windows.
    edited(out/'appIconIndicators.js',out/'appIconIndicators.js',
        ('const dashLength = Math.ceil((this._width - ((this._number - 1) * spacing)) / this._number);',
         '''const span = this._width / 2;
            const dashLength = (span - (this._number - 1) * spacing) / this._number;'''),
        ('''cr.translate(0, yOffset);
            for (let i = 0; i < this._number; i++) {
                cr.newSubPath();
                cr.rectangle(i * dashLength + i * spacing, 0, dashLength, size);''',
         '''cr.translate((this._width - span) / 2, yOffset);
            for (let i = 0; i < this._number; i++) {
                cr.newSubPath();
                cr.rectangle(i * dashLength + i * spacing, 0, dashLength, size);'''))
    edited(out/'theming.js',out/'theming.js',('''        this._updateDashOpacity();
        this._updateDashColor();
        this._adjustTheme();''','''        if (this._actor.has_style_class_name('bottom')) {
            this._transparency.disable();
        } else {
            this._updateDashOpacity();
            this._updateDashColor();
            this._adjustTheme();
        }'''))
    subprocess.run([dock/'prepare.sh',root/'aurora'],check=True)
    subprocess.run([project/'assets/wallpapers/Live/prepare.sh',root/'wall'],check=True)
    for folder in [root/'aurora',root/'wall']:
        for f in folder.iterdir():
            if f.name in ['extension.js','prefs.js','stylesheet.css','metadata.json']:continue
            if f.is_dir():shutil.copytree(f,out/f.name,dirs_exist_ok=True)
            else:shutil.copy(f,out)
    (out/'stylesheet.css').write_text('/* Aphenaris integration 2026-12-29 */\n'+'\n'.join((d/'stylesheet.css').read_text() for d in [out,root/'aurora',orbit]))
    subprocess.run(['python3',here/'desktop/draw.py',out/'icons'],check=True)
    shutil.copy(project/'Monitor/monitor.svg',out/'icons/local.aphenaris.Monitor.svg')
    aliases=dict(re.findall(r"'([^']+)':'([^']+)'",(dock/'src/icons.js').read_text()))
    (out/'aliases.json').write_text(json.dumps(aliases))
    shutil.copy(root/'aurora/extension.js',out/'aurora.js')
    edited(root/'aurora/prefs.js',out/'auroraPrefs.js',
        ("title:'Aurora'","title:'Dock'"),
        ('page.add(appearance);',"""page.add(appearance);
        const active = new Adw.SwitchRow({title:'Dock anzeigen'});
        this.getSettings('org.gnome.shell.extensions.aphenaris-control').bind('dock',active,'active',Gio.SettingsBindFlags.DEFAULT);
        appearance.add(active);"""))
    edited(root/'wall/extension.js',out/'screens.js',('function effectType(', 'export function effectType('),('this.getSettings()', "this.getSettings('org.gnome.shell.extensions.aphenaris-wallpapers')"))
    for asset in ('search.py','calculate.js','orbit_index.py'):shutil.copy(orbit/asset,out)
    edited(orbit/'extension.js',out/'orbit.js',
        ('this._entry.opacity = 136;',"""this._entry.opacity = Math.round(this.control.get_int('search-opacity')*2.55);
        this._on(this.control,'changed',(_s,key)=>{
            if (key==='search-opacity') this._fade();
            if (key==='search-width' || key==='search-gap') this._position();
        });"""),
        ('Math.min(410,m.width-48)',"Math.min(this.control.get_int('search-width'),m.width-48)"),
        ('m.y+m.height-162',"m.y+Math.max(80,m.height-44-this.control.get_int('search-gap'))"),
        ('?222:136',"?222:Math.round(this.control.get_int('search-opacity')*2.55)"))
    shutil.copy(project/'Monitor/drive_smart.py',out)
    for f in (here/'src').iterdir():shutil.copy(f,out/'schemas' if f.suffix=='.xml' else out)
    ui=out/'Settings.ui'
    content=ui.read_bytes()
    # The Debian template put the scale's grid coordinates on the outer row.
    import xml.etree.ElementTree as ET
    root=ET.fromstring(content)
    grid=root.find(".//object[@id='preview_size_grid']")
    layout=grid.find('layout')
    if layout is not None:
        grid.remove(layout)
        layout.find("property[@name='column']").text='1'
        layout.find("property[@name='row']").text='0'
        grid.find(".//object[@id='preview_size_scale']").append(layout)
    root.insert(0, ET.Comment(' Aphenaris: layout changes 2026-12-29 '))
    content=ET.tostring(root,encoding='utf-8')
    ui.write_bytes(content)
    notices=out/'notices'
    notices.mkdir()
    for name in ('GPL-2','GPL-3','LGPL-2','LGPL-2.1','LGPL-3','CC0-1.0','Apache-2.0','MPL-1.1'):
        shutil.copyfile(Path('/usr/share/common-licenses')/name,notices/name)
    for name,src in {
        'Aphenaris':'LICENSE', 'CC-BY-4.0':'LICENSES/CC-BY-4.0.txt',
        'MIT-Hardwaretest':'LICENSES/MIT-Hardwaretest','TMFMC-NOTICE':'LICENSES/TMFMC-NOTICE','MIT-GPUTaskman':'LICENSES/MIT-GPUTaskman','BSD-NVML':'LICENSES/BSD-NVML',
        'CMake':'LICENSES/CMake-Debian.txt',
        'MIT-Pulsar':'Pulsar/src/LICENSE','MIT-Process-Manager':'AppManager/MIT-Process-Manager.txt',
        'Dash-to-Dock':'Control/HINWEISE.md','DING':'Installer/DING-NOTICE',
    }.items():
        shutil.copyfile(project/src,notices/name)
    shutil.copyfile(out/'copyright',notices/'Dash-to-Dock-copyright')
    bsd=(out/'desktopIconsIntegration.js').read_text().split('*/',1)[0]
    assert '1-clause BSD' in bsd and 'POSSIBILITY OF SUCH DAMAGE' in bsd
    (notices/'BSD-1-Clause').write_text(bsd+'*/\n')
    generate(out)
    subprocess.run(['python3',here.parent/'i18n/translate.py',out],check=True)
    subprocess.run(['glib-compile-schemas','--strict',out/'schemas'],check=True)
    with zipfile.ZipFile(here/(out.name+'.shell-extension.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(out.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(out))
