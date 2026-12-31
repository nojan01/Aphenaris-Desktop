# SPDX-License-Identifier: GPL-2.0-or-later
import tempfile
from pathlib import Path
import archives

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    folder = root / 'Grüße 1'
    folder.mkdir()
    (folder / '.hidden').write_text('ok')
    other = root / '-a[1]*.txt'
    other.write_text('Voyager')
    (root / '-a1.txt').touch()
    for fmt in archives.FORMATS:
        packed = root / ('Beispiel ' + fmt)
        out = root / ('Ziel' + fmt)
        archives.pack([folder, other], packed)
        archives.unpack(packed, out)
        assert (out / folder.name / '.hidden').read_text() == 'ok'
        assert (out / other.name).read_text() == 'Voyager'
        assert len(list(out.iterdir())) == 2
        try:
            archives.pack([other], packed)
        except FileExistsError:
            pass
        else:
            raise AssertionError('overwrite')
        print(fmt, 'OK')
    import subprocess
    bad = root / 'broken.zip'
    bad.write_bytes(b'broken')
    try:
        archives.unpack(bad, root / 'broken')
    except subprocess.CalledProcessError:
        assert not (root / 'broken').exists()
    else:
        raise AssertionError('invalid ZIP accepted')
    try:
        archives.unpack(packed, folder)
    except FileExistsError:
        assert (folder / '.hidden').read_text() == 'ok'
    else:
        raise AssertionError('existing directory replaced')
    print('Invalid archive and existing directory OK')

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    src = root/'secret.txt'
    src.write_text('Voyager')
    for fmt, hide in [('.zip', False), ('.7z', False), ('.7z', True)]:
        path = root / (str(hide) + fmt)
        key = 'Test 123!' if fmt == '.zip' else 'Äpfel 123!'
        archives.pack([src], path, key, hide)
        listing = subprocess.run(['7z','l','-slt',str(path)], input=b'', capture_output=True)
        assert (b'secret.txt' in listing.stdout) != hide
        if fmt == '.zip':
            assert b'AES-256' in listing.stdout
        out = path.with_name(path.name+'-out')
        for bad in (None, 'wrong'):
            try:
                archives.unpack(path, out, bad)
            except archives.PasswordRequired:
                assert not out.exists()
            else:
                raise AssertionError('password expected')
        archives.unpack(path, out, key)
        assert (out/src.name).read_text() == 'Voyager'
        print('Encrypted', fmt, hide, 'OK')
