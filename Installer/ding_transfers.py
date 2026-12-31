"""Local DING integration for Debian 13. Never write into /usr/share."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile

FILES = ('desktopManager.js', 'fileItem.js')
KNOWN = {
    # Debian 13, 48.1.0-1
    ('8fd7f3bdbab893f4fc3e9132e5c751f412fa0e153eea459b995fbff9bc97b325',
     '1346ee4b75d7dc2d67f46f1b13c21747c2751ab69e816a85059a2247ee70d03f'),
    # User extension 85
    ('1d585e45628c51e98e5b1a9949841124e75781a552d01c1a9912783c5bc5f892',
     'd627baf53b7bd5bafc4084cb963c8ecd95f2bdc1f872e8dc7c2b6f068e7859d4'),
}
MARK = '.aphenaris-ding-copy'
# Read before dpkg removes the installer on uninstall.
PATCH = Path(__file__).with_name('ding-file-transfers.patch').read_bytes()

def transform(root, reverse=False):
    if any(p.is_symlink() for p in (root, root/'app')):
        return None
    result = {}
    hashes = []
    for name in FILES:
        path = root/'app'/name
        if path.is_symlink() or not path.is_file():
            return None
        original = data = path.read_bytes()
        edits = []
        for part in PATCH.split(b'--- a/')[1:]:
            if not part.startswith(name.encode()+b'\n'):
                continue
            hunk = part.splitlines(True)[3:]
            old, new = (b''.join(line[1:] for line in hunk if line[:1] in flags)
                        for flags in (b' -', b' +'))
            # Normalize earlier drag-only versions before checking upstream hashes.
            for variant in (new, new.replace(b'Aphenaris:', b'Velunaris:')):
                if data.count(variant) == 1:
                    data = data.replace(variant, old)
                    break
            if data.count(old) != 1:
                return None
            edits.append((old, new))
        hashes.append(hashlib.sha256(data).hexdigest())
        if reverse and data == original:
            return None
        if not reverse:
            for old, new in edits:
                data = data.replace(old, new)
        result[path] = data
    return result if tuple(hashes) in KNOWN else None

def fingerprint(root):
    digest = hashlib.sha256()
    for path in sorted(root.rglob('*')):
        if path == root/MARK:
            continue
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            return None
        digest.update(str(path.relative_to(root)).encode()+b'\0')
        if path.is_file():
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()

def write_pair(changes):
    original = {p:p.read_bytes() for p in changes}
    with tempfile.TemporaryDirectory(dir=next(iter(changes)).parent) as tmp:
        written = []
        try:
            for path, data in changes.items():
                stage = Path(tmp)/path.name
                stage.write_bytes(data)
                shutil.copymode(path,stage)
                stage.replace(path)
                written.append(path)
        except OSError:
            for path in written:
                path.write_bytes(original[path])
            raise

def configure(local, enabled, system=None):
    if local.is_symlink() or local.parent.is_symlink():
        return
    if local.is_dir():
        marker = local/MARK
        if not enabled and marker.is_file() and not marker.is_symlink():
            if marker.read_text() == fingerprint(local):
                shutil.rmtree(local)
            return
        changes = transform(local, reverse=not enabled)
        if changes and any(p.read_bytes() != v for p,v in changes.items()):
            owned = (enabled and not marker.is_symlink() and marker.is_file()
                     and marker.read_text() == fingerprint(local))
            write_pair(changes)
            if owned:
                marker.write_text(fingerprint(local))
    elif enabled and system and not os.path.lexists(local) and transform(system):
        local.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=local.parent) as tmp:
            stage = Path(tmp)/'ding'
            shutil.copytree(system, stage, symlinks=True)
            if fingerprint(stage) is None:
                return
            write_pair(transform(stage))
            (stage/MARK).write_text(fingerprint(stage))
            stage.rename(local)
