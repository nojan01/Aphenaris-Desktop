# SPDX-License-Identifier: GPL-2.0-or-later
import tempfile
from pathlib import Path
from batchrename import snapshot, plan, apply

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    a, b = root/'A.txt', root/'B.txt'
    a.write_text('a')
    b.write_text('b')
    items = snapshot([a,b])
    for pattern in ['same', '../{n}', '', 'x'*256]:
        assert all(row[3] for row in plan(items, pattern))
    assert plan(items, '{name}', 'A', 'Ä')[0][2] == 'Ä.txt'
    rows = plan(items, 'Foto_{n}', start=8, digits=2)
    assert [r[2] for r in rows] == ['Foto_08.txt', 'Foto_09.txt']
    late = root/'Foto_09.txt'
    late.symlink_to(root/'missing')
    try:
        apply(rows, str)
    except FileExistsError:
        assert late.is_symlink() and a.read_text()=='a' and b.read_text()=='b'
        assert not (root/'Foto_08.txt').exists()
    else:
        raise AssertionError
    late.unlink()
    apply(rows, str)
    assert late.read_text()=='b' and (root/'Foto_08.txt').read_text()=='a'
    folder = root/'a.b'
    folder.mkdir()
    assert plan(snapshot([folder]), '{name}_{n}')[0][2]=='a.b_001'
    print('Batch rename and rollback OK')
