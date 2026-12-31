"""Generate and sign an allowlisted snapshot. Never store signing keys in Git."""
import argparse,subprocess,json
from pathlib import Path
from update_core import REPO,validate,metadata,digest,verify_catalog
p=argparse.ArgumentParser()
p.add_argument('--source',required=True,type=Path)
p.add_argument('key',type=Path)
p.add_argument('out',type=Path)
p.add_argument('packages',type=Path,nargs='+')
args=p.parse_args()
allowed={'aphenaris-installer','aphenaris-monitor','aphenaris-voyager','weckpilot-qt6','aphenaris-gdm','aphenaris-boot'}
for path in args.packages:
    if metadata(path)['name'] not in allowed:
        p.error(f'{path.name}: excluded from the reviewed desktop release')
args.out.mkdir(parents=True,exist_ok=True)
items=[dict(metadata(f),file=f.name,size=f.stat().st_size,sha256=digest(f)) for f in args.packages]
if not args.source.is_file() or not args.source.name.endswith('.tar.gz'):
    p.error('Provide the matching source archive')
source=dict(file=args.source.name,sha256=digest(args.source),size=args.source.stat().st_size)
data=dict(source=source,repository=REPO,schema=1,packages=validate(items))
# 0.6.13 rejects unknown package names in packages. Both lists are signed.
data['packages']=[i for i in items if i['name']!='aphenaris-monitor']
data['optionalPackages']=[i for i in items if i['name']=='aphenaris-monitor']
catalog=args.out/'updates.json'
catalog.write_text(json.dumps(data,indent=2)+'\n')
subprocess.run(['/usr/bin/openssl','pkeyutl','-sign','-inkey',args.key,'-rawin','-in',catalog,
                '-out',args.out/'updates.sig'],check=True)
verify_catalog(args.out)
