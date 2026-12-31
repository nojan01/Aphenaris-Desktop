#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
pkg=./aphenaris-installer_1.0.0~rc2_all.deb
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
apt-get -s install "$pkg"
dpkg-deb -x "$pkg" "$tmp"
base="$tmp/usr/share/aphenaris-installer"
cd "$base/Installer"
cp "$OLDPWD/test-profile.sh" "$OLDPWD/test.py" .
python3 test.py
python3 - <<'PY'
import subprocess
from pathlib import Path
import system_parts as p
p.SYSTEM=Path.cwd().parent
for key,(_,pkg,ver,_) in p.PARTS.items():
    for field,want in [('Package',pkg),('Version',ver)]:
        assert subprocess.check_output(['dpkg-deb','-f',p.archive(key),field],text=True).strip()==want
    subprocess.run(['apt-get','-s','install',p.archive(key)],check=True,stdout=subprocess.DEVNULL)
PY
bash test-profile.sh
