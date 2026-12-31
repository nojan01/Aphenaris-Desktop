import os,tempfile,subprocess,unittest
from pathlib import Path
from unittest.mock import patch
import update_core as u

class UpdateTest(unittest.TestCase):
    def test_desktop_only(self):
        self.assertEqual(set(u.NAMES), {'aphenaris-installer','aphenaris-monitor','aphenaris-voyager','weckpilot-qt6','aphenaris-gdm','aphenaris-boot'})
    def test_count(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,XDG_RUNTIME_DIR=d):
            marker=Path(d)/'aphenaris-updates'
            with patch.object(u,'installed',return_value='1'):
                for version,count in [('2',1),('1',0)]:
                    self.assertEqual(u.publish_count([dict(name='aphenaris-boot',arch='all',version=version)]),count)
                    self.assertEqual(marker.read_text(),str(count))
    def test_candidate(self):
        self.assertTrue(u.newer('1.0.0~rc2','1.0.0~rc1'))
        self.assertTrue(u.newer('1.0.0','1.0.0~rc2'))
        self.assertEqual(u.REPO,'nojan01/Aphenaris-Desktop')
        with tempfile.TemporaryDirectory() as folder:
            for status,tag in [(404,'v1.0.0-rc1'),(404,'v1.0.0-rc2'),(403,''),(200,'v1.0.0')]:
                def response(url,path,limit):
                    if url.endswith('/latest') and status!=200:
                        raise u.urllib.error.HTTPError(url,status,'test',{},None)
                    path.write_text(u.json.dumps(dict(tag_name=tag,prerelease=status!=200,draft=False,assets=[])))
                with patch.object(u,'fetch',side_effect=response) as f, patch.object(u.Release,'download'), patch.object(u,'verify_catalog',return_value=[]):
                    if status==403:
                        with self.assertRaises(u.urllib.error.HTTPError):u.Release(folder)
                    elif tag.endswith('rc1'):
                        with self.assertRaises(ValueError):u.Release(folder)
                    else:u.Release(folder)
                    self.assertEqual(f.call_count,2 if status==404 else 1)

    def test_versions(self):
        items=[dict(name='weckpilot-qt6',arch='amd64',version='0.5.0'),dict(name='aphenaris-boot',arch='all',version='1.0.6')]
        with patch.object(u,'installed',side_effect=['0.4.9','1.0.6']):
            self.assertEqual([x['name'] for x in u.candidates(items)],['weckpilot-qt6'])
        with patch.object(u,'installed',side_effect=[None,'1.0.7']):
            self.assertEqual(u.candidates(items),[])
        self.assertTrue(u.newer('1.0.10','1.0.9'))
        self.assertFalse(u.newer('1.0~beta1','1.0'))
    def test_validation(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            deb=next((u.ROOT.parent/'Voyager').glob('aphenaris-voyager_0.4.19_all.deb'))
            item=dict(u.metadata(deb),file=deb.name,size=deb.stat().st_size,sha256=u.digest(deb))
            u.validate([item])
            u.verify_package(item,deb)
            for key,value in [('sha256','0'*64),('arch','amd64'),('name','unrelated-tool'),('version','0.3.8')]:
                with self.assertRaises(ValueError):u.verify_package({**item,key:value},deb)
            for key,value in [('file','../x.deb'),('name','unknown'),('arch','arm'),('size',-1)]:
                with self.assertRaises(ValueError):u.validate([{**item,key:value}])
            with self.assertRaises(ValueError):u.validate([item,item])
            (folder/'updates.json').write_text('{}')
            (folder/'updates.sig').write_bytes(bytes(64))
            with self.assertRaises(subprocess.CalledProcessError):u.verify_catalog(folder)
    def test_transfer(self):
        import io
        deb=next((u.ROOT.parent/'Voyager').glob('aphenaris-voyager_0.4.19_all.deb'))
        item=dict(u.metadata(deb),file=deb.name,size=deb.stat().st_size,sha256=u.digest(deb))
        with tempfile.TemporaryDirectory() as tmp, patch.object(u,'verify_catalog',return_value=[item]), patch.object(u,'installed',return_value='0'):
            root=Path(tmp)
            (root/'updates.json').write_bytes(b'{}')
            (root/'updates.sig').write_bytes(b'x'*64)
            (root/deb.name).write_bytes(deb.read_bytes())
            with patch.object(u.subprocess,'run') as run:
                payload=[]
                run.side_effect=lambda *a,**kw:payload.append(kw['stdin'].read())
                u.send_update(root,[deb])
            data=payload[0]
            for i,raw in enumerate([data,data[:-1],data+b'x',data[:-1]+bytes([data[-1]^1])]):
                folder=root/str(i)
                folder.mkdir()
                def receive():
                    return u.receive_update(io.BytesIO(raw),[item['name']],folder)
                if i==0:
                    self.assertEqual(receive(),[str(folder/deb.name)])
                else:
                    with self.assertRaises(ValueError): receive()
            with self.assertRaises(ValueError):u.validate([item,dict(item,name='aphenaris-boot')])
            with self.assertRaises(ValueError):u.receive_update(io.BytesIO(data),['unknown'],root)

    def test_empty(self):
        with self.assertRaises(ValueError):u.Release.__new__(u.Release).prepare(set())
        self.assertIn('--no-remove',u.apt_command(['a.deb'],False))
if __name__=='__main__':unittest.main()
