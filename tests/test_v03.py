import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tools.check import ROOT, check
from tools.install_skill import install, project_target
from tools.evaluate_router import evaluate

class V03Tests(unittest.TestCase):
    def setUp(self):
        self.entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
    def test_complete_translations(self):
        for entry in self.entries:
            path=ROOT/'skills'/entry['name']/'SKILL.ru.md'
            with self.subTest(skill=entry['name']):
                self.assertTrue(path.is_file()); self.assertIn('name: '+entry['name']+'\n',path.read_text(encoding='utf-8'))
    def test_install_russian(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=install('hyperflow',Path(tmp)/'new',True,lang='ru')
            self.assertEqual((dest/'SKILL.md').read_bytes(),(ROOT/'skills/hyperflow/SKILL.ru.md').read_bytes())
            self.assertEqual({f.name for f in dest.iterdir()},{'SKILL.md','LICENSE','NOTICE'})
    def test_invalid_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError): install('hyperflow',Path(tmp),lang='xx')
    def test_codex_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=project_target('codex',Path(tmp)); self.assertTrue(target.parent.parent.samefile(Path(tmp))); self.assertEqual(target.parts[-2:],('.agents','skills')); self.assertFalse(target.exists())
    def test_claude_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=project_target('claude-code',Path(tmp));self.assertTrue(target.parent.parent.samefile(Path(tmp))); self.assertEqual(target.parts[-2:],('.claude','skills'));self.assertFalse(target.exists())
    def test_missing_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError): project_target('codex',Path(tmp)/'missing')
    def test_project_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp);(r/'actual').mkdir()
            try: (r/'link').symlink_to(r/'actual',target_is_directory=True)
            except OSError: self.skipTest('symlinks unsupported')
            with self.assertRaises(ValueError): project_target('codex',r/'link')
    def test_cli_profiles_require_project(self):
        res=subprocess.run([sys.executable,str(ROOT/'tools/install_skill.py'),'hyperflow','--client','codex'],capture_output=True)
        self.assertNotEqual(res.returncode,0)
    def test_cli_profile_and_apply(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd=[sys.executable,str(ROOT/'tools/install_skill.py'),'hyperflow','--client','codex','--project',tmp,'--lang','ru']
            subprocess.run(cmd,check=True,capture_output=True); self.assertFalse((Path(tmp)/'.agents').exists())
            subprocess.run(cmd+['--apply'],check=True,capture_output=True);self.assertEqual((Path(tmp)/'.agents/skills/hyperflow/SKILL.md').read_bytes(),(ROOT/'skills/hyperflow/SKILL.ru.md').read_bytes())
    def test_no_overwrite_across_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=install('hyperflow',Path(tmp),True,lang='en');original=(dest/'SKILL.md').read_bytes()
            with self.assertRaises(FileExistsError): install('hyperflow',Path(tmp),True,lang='ru')
            self.assertEqual((dest/'SKILL.md').read_bytes(),original)
    def test_router_fixture_regression(self):
        cases=json.loads((ROOT/'examples/router-cases.json').read_text(encoding='utf-8'))
        r=evaluate(cases,self.entries,repeats=1);self.assertEqual(r['top1'],len(cases));self.assertEqual(r['samples'],len(cases))
    def test_router_fixture_validation(self):
        case={'query':'test','lang':'en','expected':'test-design'}
        for cases in ([],[case,case],[dict(case,expected='unknown')]):
            with self.assertRaises(ValueError): evaluate(cases,self.entries,1)
    def test_router_abstention(self):
        r=evaluate([{'query':'Prepare a cup of tea','lang':'en','expected':None}],self.entries,1);self.assertEqual(r['top1'],1)
if __name__=='__main__': unittest.main()
