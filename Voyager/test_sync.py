# SPDX-License-Identifier: GPL-2.0-or-later
import os
import tempfile
import threading
import unittest
from pathlib import Path
from foldersync import Plan, Cancelled, Changed, BLOCK


class Sync(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = [Path(tmp.name)/x for x in ('a','b')]
        self.a.mkdir()
        self.b.mkdir()
        self.stop = threading.Event()

    def scan(self,quick=True):
        self.plan = Plan(self.a, self.b, self.stop)
        return self.plan.scan(quick=quick)

    @unittest.skipIf(os.geteuid() == 0, 'Requires ordinary user permissions')
    def test_denied_subtrees(self):
        for name in ('lost+found', 'shared'):
            folder = self.b/name
            folder.mkdir(mode=0o700)
            self.addCleanup(folder.chmod, 0o700)
            folder.chmod(0)
        (self.a/'shared').mkdir()
        (self.a/'shared/hidden').touch()
        (self.a/'ok').write_text('ok')
        for quick in (True, False):
            entries = self.scan(quick)
            self.assertEqual({str(e.path) for e in entries if e.denied}, {'lost+found','shared'})
            self.assertEqual([str(e.path) for e in entries if e.direction], ['ok'])
            self.assertEqual(len(entries), 3)
        for e in entries:
            self.plan.apply(e)
        self.assertFalse((self.a/'lost+found').exists())
        self.assertEqual((self.b/'ok').read_text(), 'ok')
        with self.assertRaises(PermissionError):
            Plan(self.a, self.b/'shared', self.stop).scan()

    def test_merge(self):
        (self.a/'sub/empty').mkdir(parents=True)
        (self.a/'sub/.x').write_bytes(b'data')
        (self.b/'ü').write_bytes(b'other')
        entries = self.scan()
        self.assertEqual(len(entries),4)
        self.assertFalse((self.a/'ü').exists())
        for e in entries:
            self.plan.apply(e)
        self.assertEqual(self.scan(),[])
        self.assertTrue((self.b/'sub/empty').is_dir())

    def test_conflict(self):
        for root, data in [(self.a,b'aa'),(self.b,b'bb')]:
            (root/'x').write_bytes(data)
            os.utime(root/'x',(10,10))
        self.assertEqual(self.scan(),[])
        e, = self.scan(quick=False)
        self.assertEqual(e.direction,0)
        self.plan.apply(e)
        self.assertEqual((self.b/'x').read_bytes(),b'bb')
        e.direction = -1
        self.plan.apply(e)
        self.assertEqual((self.a/'x').read_bytes(),b'bb')

    def test_quick(self):
        for root,stamp in ((self.a,10),(self.b,20)):
            (root/'x').write_bytes(b'same')
            os.utime(root/'x',(stamp,stamp))
        plan = Plan(self.a,self.b,self.stop)
        plan.equal = lambda *args: self.fail('unexpected content comparison')
        updates = []
        entry, = plan.scan(progress=lambda n,p:updates.append((n,p)))
        self.assertEqual(entry.direction,0)
        self.assertIn((0,Path('x')),updates)
        self.assertEqual(updates[-1],(1,None))
        self.assertEqual(self.scan(quick=False),[])

    def test_scan_cancel(self):
        (self.a/'x').touch()
        with self.assertRaises(Cancelled):
            Plan(self.a,self.b,self.stop).scan(progress=lambda *args:self.stop.set())
        self.assertEqual(list(self.b.iterdir()),[])

    def test_change(self):
        (self.a/'x').touch()
        e, = self.scan()
        (self.b/'x').write_bytes(b'new')
        with self.assertRaises(Changed):
            self.plan.apply(e)
        self.assertEqual((self.b/'x').read_bytes(),b'new')

    def test_link_comparison(self):
        for root in (self.a,self.b):
            (root/'same').symlink_to('absent')
        (self.a/'different').symlink_to('left')
        (self.b/'different').symlink_to('right')
        (self.a/'only').symlink_to('target')
        for quick in (True,False):
            entries = self.scan(quick)
            self.assertEqual([e.links for e in entries],[('left','right'),('target',None)])
            self.assertTrue(all(e.kind=='blocked' and e.direction==0 for e in entries))

    def test_links(self):
        (self.a/'link').symlink_to(self.b)
        (self.a/'file').touch()
        (self.b/'file').mkdir()
        os.mkfifo(self.b/'pipe')
        self.assertEqual([e.kind for e in self.scan()],['blocked']*3)

    def test_parent(self):
        for p in (self.a,self.b):
            (p/'folder').mkdir()
        (self.a/'folder/file').touch()
        e, = self.scan()
        (self.b/'folder').rmdir()
        (self.b/'folder').symlink_to(self.a)
        with self.assertRaises(OSError):
            self.plan.apply(e)
        self.assertFalse((self.a/'file').exists())

    def test_nested(self):
        (self.a/'sub').mkdir()
        for other in (self.a,self.a/'sub'):
            with self.assertRaises(ValueError):
                Plan(self.a,other,self.stop)

    def test_cancel(self):
        (self.a/'x').write_bytes(b'A'*(BLOCK*4))
        (self.b/'x').write_bytes(b'old')
        e, = self.scan()
        e.direction = 1
        calls = iter([False,False,True])
        self.stop.is_set = lambda: next(calls)
        with self.assertRaises(Cancelled):
            self.plan.apply(e)
        self.assertEqual(list(self.b.iterdir()),[self.b/'x'])
        self.assertEqual((self.b/'x').read_bytes(),b'old')


if __name__ == '__main__':
    unittest.main()
