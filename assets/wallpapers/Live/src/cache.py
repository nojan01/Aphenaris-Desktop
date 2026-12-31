"""Private per-user wallpaper cache. Called outside the shell's UI thread."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

SOURCE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home()/".cache")/"aphenaris"/"wallpapers"
OWNED = re.compile(r"(?:[0-9]+x[0-9]+-[0-9a-f]{32}|\.build-[a-zA-Z0-9_-]{8})")
MANIFEST = json.loads((SOURCE/"images.json").read_text())


def verified(folder, size):
    try:
        if not folder.is_dir() or folder.is_symlink():
            return False
        for name, digest in MANIFEST[size].items():
            file = folder/name
            if file.is_symlink() or not file.is_file():
                return False
            with file.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    return False
        return True
    except OSError:
        return False


def prepare(sizes, force):
    sizes = list(dict.fromkeys(sizes))
    if not sizes or any(s not in MANIFEST for s in sizes):
        raise ValueError("Unbekannte Monitorgröße")
    CACHE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (CACHE/".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = [p for p in CACHE.iterdir() if OWNED.fullmatch(p.name)
                    and not p.is_symlink() and p.is_dir()]
        selected = {}
        for size in sizes:
            if not force:
                for folder in previous:
                    if folder.name.startswith(size+"-") and verified(folder, size):
                        selected[size] = folder
                        break
        missing = [s for s in sizes if s not in selected]
        if missing:
            for tool in ("gcc", "ffmpeg", "bash"):
                if not shutil.which(tool):
                    raise RuntimeError(f"{tool} fehlt. Bitte ffmpeg, gcc und libpng-dev installieren.")
            with tempfile.TemporaryDirectory(prefix=".build-", dir=CACHE) as scratch:
                work = Path(scratch)
                shutil.copytree(SOURCE/"Quellen", work/"Quellen")
                shutil.copyfile(SOURCE/"render.sh", work/"render.sh")
                subprocess.run(["bash", "render.sh", *missing], cwd=work, check=True,
                               stdout=subprocess.DEVNULL, timeout=600)
                for size in missing:
                    if not verified(work/size, size):
                        raise RuntimeError(f"Qualitätsprüfung für {size} fehlgeschlagen. Keine Freigabe.")
                for size in missing:
                    dest = CACHE/(size+"-"+uuid.uuid4().hex)
                    (work/size).rename(dest)
                    selected[size] = dest
        for old in previous:
            if old not in selected.values():
                shutil.rmtree(old, ignore_errors=True)
        return {s:str(selected[s]) for s in sizes}


if __name__ == "__main__":
    os.umask(0o077)
    try:
        os.nice(8)
        args = sys.argv[1:]
        force = args[:1] == ["--refresh"]
        print(json.dumps(prepare(args[1:] if force else args, force)))
    except Exception as error:
        print(error, file=sys.stderr)
        sys.exit(1)
