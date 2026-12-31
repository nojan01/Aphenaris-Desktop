# SPDX-License-Identifier: GPL-2.0-or-later
import subprocess
import tempfile
import threading
from pathlib import Path
from diskusage import scan

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    sub = root/'sub'
    sub.mkdir()
    (sub/'.hidden').write_bytes(b'x'*18000)
    (root/'file').write_bytes(b'y'*42)
    (sub/'hard').hardlink_to(root/'file')
    with (root/'sparse').open('wb') as stream:
        stream.truncate(1024**3)
    stop = threading.Event()
    def read():
        return scan(root, stop, lambda *_: None)
    capacity, total, count, skipped, rows = read()
    assert capacity[0] >= capacity[1] and not skipped
    expected = int(subprocess.check_output(['du','-s','-B1',str(root)]).split()[0])
    assert total == expected - root.stat().st_blocks * 512
    assert count == 4 and len(rows) == 3 and rows[0][1] == sub
    (sub/'loop').symlink_to(root)
    assert read()[1:3] == (total,count)
    stop.set()
    assert read() is None
    print('Disk usage matches du, links and cancellation OK')
