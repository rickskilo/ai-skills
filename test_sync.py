import unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import skills_sync as s

class Sync(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp).resolve()/'skills'
            p=folder/'demo/SKILL.md'
            def run(v,apply=True,undo=False): return s.sync(folder,'demo',v,apply,undo)
            run('a',False)
            self.assertFalse(p.exists())
            run('a')
            self.assertEqual(run('a'),'atualizado')
            run('b')
            run(None,undo=True)
            self.assertEqual(p.read_text(),'a')
            p.write_text('custom')
            run('c')
            run(None,undo=True)
            self.assertEqual(p.read_text(),'custom')
            p.write_text('a')
            run(None,undo=True)
            self.assertFalse(p.exists())
            p.write_text('external')
            run('b')
            self.assertEqual(p.read_text(),'external')
    def test_catalog(self):
        self.assertGreaterEqual(len(s.sources(False,[])[1]),6)
        with self.assertRaises(ValueError):s.sources(False,['../unsafe'])
    def test_remote(self):
        with patch.object(s,'fetch',side_effect=['{"sha":"'+'a'*40+'"}','{"tree":[{"path":"skills/demo/SKILL.md","mode":"100644"}]}','---\nname: demo\ndescription: exemplo\n---\ntexto']):
            self.assertIn('demo',s.sources(True,[])[1])
if __name__=='__main__': unittest.main()
