# SPDX-License-Identifier: GPL-2.0-or-later
import tempfile
import threading
from pathlib import Path
from duplicates import scan, Cancelled

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'sub').mkdir()
    first = root/'file'
    first.write_bytes(b'AB')
    (root/'sub'/'file').write_bytes(b'BA')
    (root/'link').symlink_to(first)
    (root/'hard').hardlink_to(first)
    (root/'sub'/'loop').symlink_to(root)
    (root/'.hidden').write_bytes(b'AB')
    (root/'empty').touch()
    (root/'empty2').touch()
    stop = threading.Event()
    def find(hidden):
        return scan(root, hidden, stop, lambda *_: None)
    assert find(False) == ([], 0)
    assert len(find(True)[0][0][1]) == 2
    (root/'sub'/'other').write_bytes(b'AB')
    assert len(find(False)[0][0][1]) == 2
    stop.set()
    try:
        find(False)
    except Cancelled:
        print('Duplicate scan OK')
    else:
        raise AssertionError
