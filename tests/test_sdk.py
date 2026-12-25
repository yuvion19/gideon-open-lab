import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from tools import sdk, extension_registry, build_sdk
from tools.chat_export import export_prompt
from tools.skill_router import recommend

ROOT=Path(__file__).resolve().parents[1]

class SDKTests(unittest.TestCase):
    def test_doctor(self):
        r=sdk.doctor();self.assertTrue(r['ok']);self.assertEqual(r['resources']['skills'],100);self.assertEqual(r['resources']['packs'],14);self.assertFalse(r['model_executed']);self.assertFalse(r['client_compatibility_verified']);self.assertFalse(r['network_used'])
    def test_export_parity(self):
        for lang in ('ru','en'):
            self.assertEqual(sdk.make_prompt(['hyperflow'],lang=lang),export_prompt(['hyperflow'],lang=lang))
            self.assertEqual(sdk.get_skill('hyperflow',lang),(ROOT/'skills/hyperflow'/('SKILL.ru.md' if lang=='ru' else 'SKILL.md')).read_text(encoding='utf-8'))
    def test_route_parity(self):
        self.assertEqual(sdk.suggest_skills('browser compatibility'),recommend('browser compatibility',sdk.list_skills()))
    def test_unknown_and_traversal(self):
        for value in ('../LICENSE','not-a-skill','x/y',None,'../hyperflow'):
            with self.assertRaises(ValueError):sdk.get_skill(value)
    def test_budget(self):
        with self.assertRaises(ValueError):sdk.make_prompt(['hyperflow'],max_chars=10)
    def test_doctor_fail_closed(self):
        with patch.object(sdk,'list_skills',side_effect=ValueError('bad')):self.assertFalse(sdk.doctor()['ok'])
    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/'tools/sdk.py'),'doctor'],capture_output=True,timeout=15);self.assertEqual(p.returncode,0,p.stderr);self.assertTrue(json.loads(p.stdout)['ok'])
    def test_stage_subset(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'stage';package=build_sdk.stage(ROOT,target)
            self.assertEqual(len(list((package/'skills').glob('*/*.md'))),200)
            self.assertTrue((package/'tools/mcp_local.py').is_file());self.assertFalse((package/'tools/release.py').exists());self.assertFalse((package/'docs').exists());self.assertTrue((package/'LICENSE').is_file());self.assertTrue((target/'pyproject.toml').is_file())
    def test_stage_import_closure(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/'stage'
            build_sdk.stage(ROOT,target)
            code="import sys,importlib; sys.path.insert(0,sys.argv[1]); [importlib.import_module('gideon_open_lab.tools.'+name) for name in sys.argv[2:]]"
            result=subprocess.run([sys.executable,'-I','-c',code,str(target/'src'),*build_sdk.MODULES],cwd=d,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
    def test_build_reject_existing(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):build_sdk.build(ROOT,Path(d))

class ExtensionTests(unittest.TestCase):
    data=b'example artifact\n'
    def descriptor(self):
        return {'schema_version':1,'id':'example/skill-pack','version':'1.0.0','kind':'skill-pack','license':'Apache-2.0','source':'https://example.org/source','size_bytes':len(self.data),'sha256':hashlib.sha256(self.data).hexdigest()}
    def test_descriptor(self):self.assertEqual(extension_registry.validate_extension(self.descriptor()),self.descriptor())
    def test_reject_bad_fields(self):
        for k,v in [('id','../escape'),('version','01.0.0'),('schema_version',True),('kind','executable'),('source','https://user:secret@example.org'),('source','https://example.org/?token=test'),('source','file:///tmp/x'),('size_bytes',True),('size_bytes',20_000_001),('sha256','x'*64)]:
            with self.subTest(k=k,v=v):
                d=self.descriptor();d[k]=v
                with self.assertRaises(ValueError):extension_registry.validate_extension(d)
        d=self.descriptor();d['command']='python arbitrary.py'
        with self.assertRaises(ValueError):extension_registry.validate_extension(d)
    def test_local_integrity(self):
        # On macOS normalize only the temp test path; do not broaden production path handling.
        with tempfile.TemporaryDirectory() as d:
            path=Path(d).resolve()/'artifact';path.write_bytes(self.data)
            r=extension_registry.verify_extension(self.descriptor(),path);self.assertTrue(r['integrity_verified']);self.assertFalse(r['publisher_verified']);self.assertFalse(r['executed'])
            path.write_bytes(b'X'+self.data[1:]);self.assertRaises(ValueError,extension_registry.verify_extension,self.descriptor(),path)
    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d).resolve();original=path/'a';original.write_bytes(self.data);link=path/'link'
            try:link.symlink_to(original)
            except OSError:self.skipTest('symlinks unavailable')
            self.assertRaises(ValueError,extension_registry.verify_extension,self.descriptor(),link)
