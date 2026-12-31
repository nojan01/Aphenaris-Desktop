# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
"""Compare local trees without following symlinks. No deletion or automatic replacement."""
import ctypes
import os
import secrets
import stat
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from pathlib import Path

DIR = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
BLOCK = 512 * 1024
# Linux renameat2 with RENAME_NOREPLACE works without hard-link support.
rename_new = ctypes.CDLL(None, use_errno=True).renameat2
rename_new.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
rename_new.restype = ctypes.c_int


class Changed(Exception):
    pass


class Cancelled(Exception):
    pass


def check(stop):
    if stop.is_set():
        raise Cancelled()


def info(fd, name):
    try:
        return os.stat(name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return None


def identity(s):
    if s is None:
        return None
    return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def verify(s, expected, path):
    if identity(s) != identity(expected):
        raise Changed(path)


@dataclass
class Entry:
    path: Path
    sides: tuple
    kind: str
    direction: int = 0  # 1 left to right, -1 right to left, 0 skip
    links: tuple = ()
    denied: bool = False


class Plan:
    def __init__(self, left, right, stop):
        self.roots = tuple(Path(p).resolve(strict=True) for p in (left, right))
        a, b = self.roots
        if a.samefile(b) or a in b.parents or b in a.parents:
            raise ValueError()
        self.stop = stop
        self.entries = []
        self.dirs = [{}, {}]

    @contextmanager
    def directory(self, side, path, create=False):
        fd = os.open(self.roots[side], DIR)
        try:
            current = Path()
            for part in (None, *path.parts):
                if part is not None:
                    current /= part
                    if create and current not in self.dirs[side]:
                        os.mkdir(part, 0o700, dir_fd=fd)
                        self.dirs[side][current] = info(fd, part)
                    child = os.open(part, DIR, dir_fd=fd)
                    os.close(fd)
                    fd = child
                expected = self.dirs[side].get(current)
                if expected is None or not os.path.samestat(os.fstat(fd), expected):
                    raise Changed(current)
            yield fd
        finally:
            os.close(fd)

    @contextmanager
    def reader(self, fd, path, expected):
        with os.fdopen(os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                               dir_fd=fd), 'rb') as f:
            verify(os.fstat(f.fileno()), expected, path)
            yield f
            verify(os.fstat(f.fileno()), expected, path)

    def equal(self, fds, path, sides):
        if sides[0].st_size != sides[1].st_size:
            return False
        with self.reader(fds[0], path, sides[0]) as a, self.reader(fds[1], path, sides[1]) as b:
            while True:
                check(self.stop)
                chunk = a.read(BLOCK)
                if chunk != b.read(BLOCK):
                    return False
                if not chunk:
                    return True

    def scan(self, *, quick=True, progress=None):
        checked = 0
        for i, root in enumerate(self.roots):
            self.dirs[i][Path()] = root.lstat()
        todo = [(Path(), None)]
        while todo:
            check(self.stop)
            folder, pending = todo.pop()
            if progress:
                progress(checked, folder)
            with ExitStack() as stack:
                try:
                    fds = [stack.enter_context(self.directory(i, folder)) if folder in self.dirs[i]
                           else None for i in range(2)]
                    names = set()
                    for fd in fds:
                        if fd is not None:
                            with os.scandir(fd) as listing:
                                for item in listing:
                                    check(self.stop)
                                    names.add(item.name)
                except PermissionError:
                    # An incomplete listing must never imply missing files on either side.
                    if not folder.parts:
                        raise
                    self.entries.append(Entry(folder, (None, None), 'blocked', denied=True))
                    continue
                if pending:
                    self.entries.append(pending)
                for name in names:
                    check(self.stop)
                    path = folder / name
                    try:
                        sides = tuple(info(fd, name) if fd is not None else None for fd in fds)
                        found = [s for s in sides if s is not None]
                        if not found:
                            raise Changed(path)
                        direction = 0 if len(found)==2 else (1 if sides[0] else -1)
                        if all(stat.S_ISDIR(s.st_mode) for s in found):
                            for i, s in enumerate(sides):
                                if s:
                                    self.dirs[i][path] = s
                            child = Entry(path, sides, 'folder', direction) if direction else None
                            todo.append((path, child))
                        elif all(stat.S_ISREG(s.st_mode) for s in found):
                            if progress:
                                progress(checked, path)
                            if direction:
                                differs = True
                            elif quick:
                                left, right = sides
                                differs = (left.st_size, left.st_mtime_ns) != (right.st_size, right.st_mtime_ns)
                            else:
                                differs = not self.equal(fds, path, sides)
                            checked += 1
                            if differs:
                                self.entries.append(Entry(path, sides, 'file', direction))
                        elif all(stat.S_ISLNK(s.st_mode) for s in found):
                            # Compare the link text itself, never follow either target.
                            links = tuple(os.readlink(name, dir_fd=fd) if s else None
                                          for fd, s in zip(fds, sides))
                            if links[0] != links[1]:
                                self.entries.append(Entry(path, sides, 'blocked', links=links))
                        else:
                            self.entries.append(Entry(path, sides, 'blocked'))
                    except PermissionError:
                        self.entries.append(Entry(path, (None, None), 'blocked', denied=True))
        check(self.stop)
        self.entries.sort(key=lambda e: (e.kind == "blocked", e.path.parts))
        check(self.stop)
        if progress:
            progress(checked, None)
        return self.entries

    def apply(self, entry):
        check(self.stop)
        if entry.kind == 'blocked' or entry.direction not in (-1, 1):
            return
        src = 0 if entry.direction == 1 else 1
        dst = 1-src
        path = entry.path
        before, old = entry.sides[src], entry.sides[dst]
        if before is None:
            raise Changed(path)
        with self.directory(src, path.parent) as a, self.directory(dst, path.parent, True) as b:
            verify(info(a, path.name), before, path)
            verify(info(b, path.name), old, path)
            if entry.kind == 'folder':
                with self.directory(dst, path, True):
                    return
            tmp = '.voyager-' + secrets.token_hex(16)
            out = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=b)
            try:
                with os.fdopen(out, 'wb') as target, self.reader(a, path, before) as source:
                    while True:
                        check(self.stop)
                        chunk = source.read(BLOCK)
                        if not chunk:
                            break
                        target.write(chunk)
                    target.flush()
                    os.fchmod(out, (old or before).st_mode & 0o777)
                    os.utime(out, ns=(before.st_atime_ns, before.st_mtime_ns))
                    os.fsync(out)
                check(self.stop)
                verify(info(a, path.name), before, path)
                verify(info(b, path.name), old, path)
                if old is None:
                    if rename_new(b, os.fsencode(tmp), b, os.fsencode(path.name), 1):
                        err = ctypes.get_errno()
                        raise OSError(err, os.strerror(err), path)
                else:
                    os.replace(tmp, path.name, src_dir_fd=b, dst_dir_fd=b)
                tmp = None
            finally:
                if tmp:
                    os.unlink(tmp, dir_fd=b)
