#!/bin/bash
set -eu
cd "$(dirname "$0")"
root=${W:-$(realpath ..)}
dir=${1:?Zielverzeichnis fehlt}
mkdir -p "$dir"
cp -r src/. "$dir/"
glib-compile-schemas --strict "$dir/schemas"
for name in Aurora Polarnacht Deep-Space Eclipse Nebula-V2 Orbital; do
    cp "$root/${name%-V2}-Live/live/light.glsl" "$dir/$name.glsl"
done
cp "$root/Deep-Space-Live/live/scene.png" "$dir/atlas.png"
cp -r "$root/Kollektion/Quellen" "$root/Kollektion/render.sh" "$dir/"
python3 - "$root/Kollektion" "$dir" <<'PY'
from pathlib import Path
import hashlib,json,sys
source,target=map(Path,sys.argv[1:])
manifest={}
for line in Path('Quellen.sha256').read_text().splitlines():
    digest,name=line.split('  ',1)
    parts=Path(name).parts
    if len(parts)!=3 or parts[0]!='Kollektion' or not parts[1][0].isdigit(): continue
    size,file=parts[1:]
    if hashlib.sha256((source/size/file).read_bytes()).hexdigest()!=digest:
        raise SystemExit('Referenzbild verändert: '+name)
    manifest.setdefault(size,{})[file]=digest
assert len(manifest)==10 and all(len(group)==6 for group in manifest.values())
(target/'images.json').write_text(json.dumps(manifest,sort_keys=True))
PY
