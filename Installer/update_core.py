# SPDX-License-Identifier: GPL-2.0-or-later
"""Aphenaris release client. Background checks fetch metadata only."""
from pathlib import Path
import hashlib, json, os, re, shutil, subprocess, tempfile, urllib.request, urllib.error

ROOT=Path(__file__).resolve().parent
REPO='nojan01/Aphenaris-Desktop'
NAMES={'aphenaris-installer':'Aphenaris Desktop · Control, Dock, Orbit',
       'aphenaris-monitor':'Aphenaris Systemmonitor',
       'aphenaris-voyager':'Aphenaris Voyager','weckpilot-qt6':'Aphenaris Pulsar',
       'aphenaris-gdm':'Aphenaris Login','aphenaris-boot':'Aphenaris Boot'}
MAX=256*1024*1024

def output(*args):
    return subprocess.check_output(args,text=True,timeout=30,stderr=subprocess.DEVNULL).strip()

def installed(name):
    result=subprocess.run(['/usr/bin/dpkg-query','-W','-f=${db:Status-Status} ${Version}',name],text=True,capture_output=True)
    return result.stdout.split()[1] if result.stdout.startswith('installed ') else None

def newer(version,current):
    return subprocess.run(['/usr/bin/dpkg','--compare-versions',version,'gt',current]).returncode==0

def metadata(path):
    name,version,arch=[output('/usr/bin/dpkg-deb','-f',str(path),k) for k in ('Package','Version','Architecture')]
    return dict(name=name,version=version,arch=arch)

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def validate(items):
    seen=set()
    filenames=set()
    if not isinstance(items,list) or not items: raise ValueError('catalog')
    for item in items:
        name=item['name']
        if name not in NAMES or name in seen: raise ValueError('package')
        seen.add(name)
        if item['arch'] not in ('all','amd64') or not re.fullmatch(r'[0-9][0-9A-Za-z.+~-]{0,80}',item['version']):
            raise ValueError('version')
        if not re.fullmatch(r'[a-z0-9][A-Za-z0-9.+_~-]*\.deb',item['file']) or not re.fullmatch('[a-f0-9]{64}',item['sha256']):
            raise ValueError('asset')
        if item['file'] in filenames: raise ValueError('duplicate file')
        filenames.add(item['file'])
        if type(item['size']) is not int or not 0<item['size']<=MAX: raise ValueError('size')
    return items

def verify_catalog(folder,key=None):
    if key is None: key=ROOT/'release.pem'
    subprocess.run(['/usr/bin/openssl','pkeyutl','-verify','-pubin','-inkey',str(key),'-rawin',
                    '-in',str(folder/'updates.json'),'-sigfile',str(folder/'updates.sig')],
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=15)
    data=json.loads((folder/'updates.json').read_bytes())
    if data['repository']!=REPO or data['schema']!=1: raise ValueError('catalog')
    return validate(data['packages']+data.get('optionalPackages',[]))

def verify_package(item,path):
    if path.stat().st_size!=item['size'] or digest(path)!=item['sha256']: raise ValueError('checksum')
    if any(item[k]!=v for k,v in metadata(path).items()): raise ValueError('metadata')

def candidates(items):
    arch=output('/usr/bin/dpkg','--print-architecture')
    result=[]
    for item in items:
        old=installed(item['name'])
        if old and item['arch'] in ('all',arch) and newer(item['version'],old):
            result.append(dict(item,old=old))
    return result

def fetch(endpoint,path,limit,asset=False):
    accept='application/octet-stream' if asset else 'application/vnd.github+json'
    gh=shutil.which('gh')
    if gh:
        # gh handles the private repository credential and asset redirects.
        with path.open('wb') as out:
            result=subprocess.run([gh,'api','--hostname','github.com','-H','Accept: '+accept,endpoint],
                stdout=out,stderr=subprocess.DEVNULL,timeout=240,env=dict(os.environ,GH_PROMPT_DISABLED='1'))
        if result.returncode==0:
            if path.stat().st_size>limit: raise ValueError('size')
            return
    req=urllib.request.Request('https://api.github.com/'+endpoint,headers={'Accept':accept,'User-Agent':'Aphenaris-Control'})
    with urllib.request.urlopen(req,timeout=30) as response,path.open('wb') as out:
        if not response.url.startswith('https://'): raise ValueError('transport')
        while chunk:=response.read(131072):
            if out.tell()+len(chunk)>limit: raise ValueError('size')
            out.write(chunk)

class Release:
    def __init__(self,folder):
        self.folder=Path(folder)
        self.api='repos/'+REPO+'/releases/'
        # Bootstrap this RC when the new repository has no stable release yet.
        bootstrap = False
        try:
            fetch(self.api+'latest',self.folder/'latest',2**22)
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            bootstrap = True
            fetch(self.api+'tags/v1.0.0-rc2',self.folder/'latest',2**22)
        info=json.loads((self.folder/'latest').read_bytes())
        if info['draft'] or (bootstrap and info.get('tag_name') != 'v1.0.0-rc2'):
            raise ValueError('release')
        if info['prerelease'] and not bootstrap:
            raise ValueError('release')
        self.assets={a['name']:a for a in info['assets']}
        for name in ['updates.json','updates.sig']:
            self.download(name,65536)
        self.packages=verify_catalog(self.folder)
        for item in self.packages:
            asset=self.assets.get(item['file'])
            if not asset or asset['state']!='uploaded' or asset['size']!=item['size']:
                raise ValueError('incomplete release')

    def download(self,name,limit):
        a=self.assets[name]
        if not 0<a['size']<=limit: raise ValueError('size')
        dest=self.folder/name
        fetch(self.api+'assets/'+str(int(a['id'])),dest,limit,True)
        if dest.stat().st_size!=a['size']: raise ValueError('size')
        return dest

    def prepare(self,selected):
        if not selected: raise ValueError('selection')
        paths=[]
        for item in candidates(self.packages):
            if item['name'] in selected:
                path=self.download(item['file'],item['size'])
                verify_package(item,path)
                paths.append(str(path.resolve()))
        if len(paths)!=len(selected): raise ValueError('changed')
        return paths

def apt_command(paths,simulate):
    return ['/usr/bin/apt-get','-s' if simulate else '-y',
            '--no-remove','-o','DPkg::Lock::Timeout=90','--no-install-recommends','install',*paths]

def transfer(stream,src,size):
    while size:
        chunk=src.read(min(size,131072))
        if not chunk: raise ValueError('incomplete update')
        stream.write(chunk)
        size-=len(chunk)

def send_update(folder,paths):
    # pkexec only receives fixed package names and a byte stream, never user paths.
    folder=Path(folder)
    by_file={item['file']:item for item in verify_catalog(folder)}
    selected=[by_file[Path(path).name] for path in paths]
    with tempfile.TemporaryFile() as stream:
        for name in ('updates.json','updates.sig'):
            raw=(folder/name).read_bytes()
            if not 0<len(raw)<=65536: raise ValueError('size')
            stream.write(len(raw).to_bytes(4,'big'))
            stream.write(raw)
        for item in selected:
            with (folder/item['file']).open('rb') as src:
                transfer(stream,src,item['size'])
        stream.seek(0)
        helper='/usr/share/aphenaris-installer/Installer/update_core.py'
        subprocess.run(['/usr/bin/pkexec','/usr/bin/python3','-I',helper,'--install',
                        *[i['name'] for i in selected]],stdin=stream,check=True,cwd='/',
                       stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')

def receive_update(stream,chosen,folder):
    if not chosen or len(set(chosen))!=len(chosen) or not set(chosen)<=NAMES.keys():
        raise ValueError('selection')
    for name in ('updates.json','updates.sig'):
        header=stream.read(4)
        size=int.from_bytes(header,'big')
        if len(header)!=4 or not 0<size<=65536: raise ValueError('size')
        with (folder/name).open('xb') as dest:
            transfer(dest,stream,size)
    allowed={i['name']:i for i in candidates(verify_catalog(folder))}
    paths=[]
    for name in chosen:
        if name not in allowed: raise ValueError('changed')
        item=allowed[name]
        path=folder/item['file']
        with path.open('xb') as dest:
            transfer(dest,stream,item['size'])
        verify_package(item,path)
        paths.append(str(path))
    if stream.read(1): raise ValueError('extra data')
    return paths

def package_transaction(paths, chosen, backup):
    """Called only after signature and selection checks, under the update lock."""
    def run(args):
        subprocess.run(args,check=True,cwd=str(backup),stdin=subprocess.DEVNULL)
    run(apt_command(paths,True))
    before={name:installed(name) for name in chosen}
    if not all(before.values()):
        raise RuntimeError('Package selection changed')
    run(['/usr/bin/dpkg-repack',*chosen])
    saved=list(backup.glob('*.deb'))
    info=[metadata(p) for p in saved]
    if len(saved)!=len(chosen) or {i['name']:i['version'] for i in info}!=before:
        raise RuntimeError('Incomplete recovery packages')
    if any(installed(k)!=v for k,v in before.items()):
        raise RuntimeError('Package selection changed')
    try:
        run(apt_command(paths,False))
        for path in paths:
            item=metadata(path)
            if installed(item['name'])!=item['version']:
                raise RuntimeError('Unexpected version after update')
    except (OSError,subprocess.CalledProcessError,RuntimeError) as failure:
        if any(installed(k)!=v for k,v in before.items()):
            # Restore only this transaction's Aphenaris packages. No forced removals.
            try:
                run(['/usr/bin/dpkg','--install',*map(str,saved)])
                if any(installed(k)!=v for k,v in before.items()):
                    raise RuntimeError('Unexpected version after recovery')
            except Exception:
                print('APHENARIS_RECOVERY_FAILED',backup,flush=True)
                raise
            print('APHENARIS_RECOVERED',flush=True)
        raise failure


def install_update(stream,chosen):
    import fcntl
    if os.getuid()!=0: raise PermissionError('administrator required')
    with open('/run/aphenaris-update.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with tempfile.TemporaryDirectory(dir='/var/tmp',prefix='aphenaris-') as tmp:
            paths=receive_update(stream,chosen,Path(tmp))
            backup=Path(tempfile.mkdtemp(dir='/var/backups',prefix='aphenaris-'))
            try:
                package_transaction(paths,chosen,backup)
            except Exception:
                if not list(backup.glob('*.deb')):
                    shutil.rmtree(backup)
                raise
            else:
                shutil.rmtree(backup)

def publish_count(items):
    """Report only a count to this login session. Never use it to authorize installs."""
    count=len(candidates(items))
    runtime=os.environ.get('XDG_RUNTIME_DIR')
    if runtime:
        try:
            from gi.repository import GLib
            GLib.file_set_contents(str(Path(runtime)/'aphenaris-updates'),str(count).encode())
        except (ImportError,OSError):
            pass
        except GLib.Error:
            pass
    return count

def check_only():
    with tempfile.TemporaryDirectory(prefix='aphenaris-check-') as folder:
        release=Release(folder)
        return publish_count(release.packages)

if __name__=='__main__':
    import sys
    if sys.argv[1:2]==['--install']:
        try:
            install_update(sys.stdin.buffer,sys.argv[2:])
        except Exception as exc:
            print(str(exc)[:160],flush=True)
            raise SystemExit(1)
        raise SystemExit(0)
    if sys.argv[1:]!=['--check'] or not os.getuid():raise SystemExit(2)
    try:
        print(check_only())
    except Exception:
        # Keep the last known count on network errors and invalid signatures.
        raise SystemExit(1)
