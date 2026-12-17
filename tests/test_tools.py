import json, shutil, tempfile, unittest, subprocess, sys
from pathlib import Path
from tools.check import check, ROOT
from tools.install_skill import install
from tools.context_budget import measure

class ToolTests(unittest.TestCase):
    def test_release_structure(self): self.assertEqual(check(ROOT),[])
    def test_secret_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'secret.txt').write_text('ghp_'+'a'*36)
            self.assertIn('possible secret: secret.txt',check(p))
    def test_catalog_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'catalog').mkdir(); row={'name':'x','url':'https://example.com','status':'catalog-only','runtime_test':'not-run'}
            (p/'catalog/tools.json').write_text(json.dumps([row,row]))
            self.assertTrue(any('duplicate catalog' in e for e in check(p)))
    def test_dry_run_no_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'new'; dest=install('hyperflow',target); self.assertFalse(target.exists()); self.assertEqual(dest.name,'hyperflow')
    def test_install_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp); dest=install('hyperflow',target,True)
            self.assertEqual((dest/'SKILL.md').read_bytes(),(ROOT/'skills/hyperflow/SKILL.md').read_bytes())
            self.assertEqual((dest/'LICENSE').read_bytes(),(ROOT/'LICENSE').read_bytes())
            self.assertEqual((dest/'NOTICE').read_bytes(),(ROOT/'NOTICE').read_bytes())
            with self.assertRaises(FileExistsError): install('hyperflow',target,True)
    def test_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ('../hyperflow','a/b','../..','unknown'):
                with self.assertRaises(ValueError): install(name,Path(tmp))
    def test_utf8_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'text'; path.write_text('aЖ',encoding='utf-8'); self.assertEqual(measure([path]),(2,3))
    def test_budget_exit(self):
        result=subprocess.run([sys.executable,str(ROOT/'tools/context_budget.py'),str(ROOT/'README.md'),'--max-chars','1'],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
    def test_skill_names_match(self):
        self.assertEqual({p.parent.name for p in (ROOT/'skills').glob('*/SKILL.md')},{e['name'] for e in json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))})
if __name__=='__main__': unittest.main()
