# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import ctypes
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

FORMATS = ('.zip', '.7z', '.tar.gz', '.tar.xz', '.tar.bz2', '.tar')
SUFFIXES = FORMATS + ('.tgz', '.txz', '.tbz2')


def suffix(name):
    return next((s for s in SUFFIXES if name.lower().endswith(s)), '')


def publish(source, target):
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    if rename(-100, os.fsencode(source), -100, os.fsencode(target), 1):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), target.name)


def run(args, cwd):
    subprocess.run(args, cwd=cwd, check=True, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class PasswordRequired(Exception):
    pass


def seven(args, cwd, password, extracting=False):
    # The bare -p switch asks 7-Zip to read stdin. Never append the secret.
    if password is not None and (not password or any(c in password for c in '\r\n\0')):
        raise ValueError('Invalid password')
    data = b'' if password is None else (password + '\n').encode('utf-8')
    result = subprocess.run(args, cwd=cwd, input=data, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env={**os.environ, 'LC_ALL': 'C.UTF-8'})
    if result.returncode:
        if extracting and b'Enter password (will not be echoed)' in result.stdout:
            raise PasswordRequired()
        raise subprocess.CalledProcessError(result.returncode, args)
    if password is not None and not extracting and b'Enter password' not in result.stdout:
        raise RuntimeError('Encryption unavailable')


def pack(files, target, password=None, hide_names=False):
    fmt = suffix(target.name)
    if password is not None and (fmt not in ('.zip', '.7z') or
            (fmt == '.zip' and not all(32 <= ord(c) <= 126 for c in password))):
        raise ValueError('Invalid password or format')
    if hide_names and (fmt != '.7z' or not password):
        raise ValueError('Invalid encryption settings')
    base = files[0].parent
    if fmt not in FORMATS or any(p.parent != base or p.is_symlink() for p in files):
        raise ValueError(target.name)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / ('data' + fmt)
        if fmt in ('.zip', '.7z'):
            options = []
            if password is not None:
                options = ['-p', '-mem=AES256' if fmt == '.zip' else
                           ('-mhe=on' if hide_names else '-mhe=off')]
            seven(['/usr/bin/7z', 'a', '-snl', '-spd', '-t' + fmt[1:], *options, '--',
                   str(staged), *('./' + p.name for p in files)], base, password)
        else:
            with tarfile.open(staged, 'w:' + fmt[5:]) as archive:
                for p in files:
                    archive.add(p, arcname=p.name)
        publish(staged, target)


def unpack(source, target, password=None):
    fmt = suffix(source.name)
    if not fmt or source.is_symlink() or not source.is_file():
        raise ValueError(source.name)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / 'data'
        staged.mkdir()
        # Only the empty staging directory is writable by the extractor.
        name = '/input' + fmt
        cmd = ['/usr/bin/bwrap', '--unshare-all', '--die-with-parent',
               '--clearenv', '--setenv', 'PATH', '/usr/bin', '--setenv', 'LANG', 'C.UTF-8',
               '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin',
               '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
               '--dev', '/dev', '--ro-bind', str(source), name,
               '--bind', str(staged), '/out', '--chdir', '/out']
        if fmt in ('.zip', '.7z'):
            cmd += ['/usr/bin/7z', 'x', '-aos', '-t' + fmt[1:], name]
            seven(cmd, staged, password, extracting=True)
        else:
            cmd += ['/usr/bin/tar', '--no-same-owner', '--no-same-permissions', '-xf', name]
            run(cmd, staged)
        publish(staged, target)
