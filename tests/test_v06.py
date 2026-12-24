import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tools.check import ROOT, check
from tools.install_pack import install_pack, load_packs, validate_packs
from tools.install_skill import install, project_target
from tools.catalog_widget import render_catalog

class V06Tests(unittest.TestCase):
    def test_packs_registry(self):
        packs=load_packs()
        # Preserve the original ordered pack membership while allowing the
        # explicitly reviewed additions in the 0.8 catalog.
        expected={
            'starter':['hyperflow','task-brief-design','context-pack','test-design','project-handoff'],
            'web-quality':['web-performance','accessibility-audit','html-offline-app','static-link-audit','design-system'],
            'secure-release':['security-release','privacy-sanitize','dependency-audit','release-packaging','portable-archive-review','backup-restore'],
            '3d-game':['3d-reference-audit','3d-performance','asset-license-audit','game-loop','benchmark-design'],
            'data-quality':['data-quality','csv-quality-audit','offline-data','api-contract','documentation'],
            'cross-browser-web':['browser-compatibility','localization-rtl','accessibility-audit','performance-regression','static-link-audit'],
            'reliable-workflows':['source-verification','resumable-jobs','backup-restore','test-design','project-handoff'],
        }
        self.assertEqual({pack['name']:pack['skills'] for pack in packs if pack['name'] in expected},expected)
        self.assertEqual(len({pack['name'] for pack in packs}),len(packs))
    def test_pack_dry_run(self):
        with tempfile.TemporaryDirectory() as t:
            target=Path(t)/'new';plan=install_pack('starter',target)
            self.assertEqual(len(plan),5);self.assertFalse(target.exists())
    def test_pack_apply_russian(self):
        with tempfile.TemporaryDirectory() as t:
            target=project_target('codex',Path(t));paths=install_pack('starter',target,True,'ru')
            for path in paths:
                self.assertEqual((path/'SKILL.md').read_bytes(),(ROOT/'skills'/path.name/'SKILL.ru.md').read_bytes())
                self.assertEqual({x.name for x in path.iterdir()},{'SKILL.md','LICENSE','NOTICE'})
    def test_pack_preflights_late_conflict(self):
        with tempfile.TemporaryDirectory() as t:
            target=Path(t);existing=target/'project-handoff';existing.mkdir();(existing/'keep').write_text('keep')
            with self.assertRaises(FileExistsError):install_pack('starter',target,True)
            self.assertEqual(list(target.iterdir()),[existing]);self.assertEqual((existing/'keep').read_text(),'keep')
    def test_pack_case_conflict(self):
        with tempfile.TemporaryDirectory() as t:
            target=Path(t);(target/'HyperFlow').mkdir()
            with self.assertRaises(FileExistsError):install_pack('starter',target,True)
            self.assertEqual(len(list(target.iterdir())),1)
    def test_single_case_conflict(self):
        with tempfile.TemporaryDirectory() as t:
            target=Path(t);(target/'HyperFlow').mkdir()
            with self.assertRaises(FileExistsError):install('hyperflow',target,True)
    def test_file_ancestor(self):
        with tempfile.TemporaryDirectory() as t:
            file=Path(t)/'file';file.write_text('keep')
            for call in (lambda:install_pack('starter',file/'nested'),lambda:install('hyperflow',file/'nested')):
                with self.assertRaises(ValueError):call()
            self.assertEqual(file.read_text(),'keep')
    def test_pack_target_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            target=Path(t);actual=target/'actual';actual.mkdir()
            try:(target/'link').symlink_to(actual,target_is_directory=True)
            except OSError:self.skipTest('symlinks unsupported')
            with self.assertRaises(ValueError):install_pack('starter',target/'link',True)
            self.assertEqual(list(actual.iterdir()),[])
    def test_bad_pack_registry(self):
        row=dict(name='x',title='x',title_ru='x',skills=['hyperflow'])
        for rows in ([],[row,row],[dict(row,skills=['hyperflow','hyperflow'])],[dict(row,skills=['unknown'])],[dict(row,name='../x')],[dict(row,skills=[{}])]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):validate_packs(rows,{'hyperflow'})
    def test_pack_unknown(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):install_pack('unknown',Path(t),True)
            self.assertEqual(list(Path(t).iterdir()),[])
    def test_pack_invalid_lang(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):install_pack('starter',Path(t),True,'xx')
            self.assertEqual(list(Path(t).iterdir()),[])
    def test_cli_list_and_dry_run(self):
        cmd=[sys.executable,str(ROOT/'tools/install_pack.py')]
        res=subprocess.run(cmd+['--list'],capture_output=True,check=True,text=True);self.assertIn('secure-release',res.stdout)
        with tempfile.TemporaryDirectory() as t:
            target=Path(t)/'new';subprocess.run(cmd+['3d-game','--target',str(target)],capture_output=True,check=True);self.assertFalse(target.exists())
    def test_catalog_review_count(self):
        rows=json.loads((ROOT/'catalog/tools.json').read_text())
        self.assertEqual(len(rows),55);self.assertEqual(sum(r['license_review']=='source-reviewed' for r in rows),16)
        self.assertTrue(all(r['runtime_test']=='not-run' for r in rows))
    def test_catalog_evidence_validation(self):
        row=next(r for r in json.loads((ROOT/'catalog/tools.json').read_text()) if r['license_review']=='source-reviewed')
        for changes,expected in [({'license_source':'javascript:alert(1)'},'missing license evidence'),({'license_checked':'yesterday'},'invalid license review date'),({'license_review':'pending'},'unexpected license status'),({'runtime_test':'passed'},'unexpected unverified status')]:
            with self.subTest(changes=changes),tempfile.TemporaryDirectory() as t:
                p=Path(t);(p/'catalog').mkdir();(p/'catalog/tools.json').write_text(json.dumps([dict(row,**changes)]));self.assertTrue(any(expected in e for e in check(p)))
    def test_catalog_markup_escapes_text(self):
        row=dict(name='<script>bad</script>',url='https://example.com',category='web',license_review='source-reviewed',license_source='https://example.com/license',license_id='MIT',license_checked='2026-12-17',license_scope='<img src=x onerror=alert(1)>')
        output=render_catalog([row]);self.assertNotIn('<script>bad',output);self.assertNotIn('<img src=x',output);self.assertIn('&lt;img',output)
    def test_catalog_refuses_bad_links(self):
        row=dict(name='x',category='web',license_review='pending')
        for url in ('javascript:alert(1)','https://user:password@example.com/','https://example.com\\evil','https://example.com/\n'):
            with self.subTest(url=url),self.assertRaises(ValueError):render_catalog([dict(row,url=url)])

if __name__=='__main__':unittest.main()
