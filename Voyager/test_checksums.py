# SPDX-License-Identifier: GPL-2.0-or-later
import subprocess
import tempfile
import threading
from pathlib import Path
import checksums as c

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'Test Datei'
    stop = threading.Event()
    for data in (b'', b'Voyager', bytes(range(256))*9000):
        path.write_bytes(data)
        values = c.calculate([path], stop, lambda *_: None)[0]
        for cmd, value in zip(('sha256sum','sha512sum','sha1sum','md5sum'), values):
            expected = subprocess.check_output([cmd, str(path)], text=True)
            assert c.parse(expected) == value == c.parse(value.upper())
            assert c.parse(value+' *example') == value
            assert not c.parse(expected+expected)
    assert not c.parse('z'*64)
    try:
        c.calculate([path], stop, lambda *_: path.write_bytes(b'changed'))
    except c.Changed:
        pass
    else:
        raise AssertionError
    stop.set()
    assert c.calculate([path], stop, lambda *_: None) is None
    print('Checksums, file changes and cancellation OK')
