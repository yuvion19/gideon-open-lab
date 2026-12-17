import json
from pathlib import Path
import stat
import tempfile
import unittest
import zipfile
from tools.check import ROOT
from tools.csv_audit import audit as csv_audit
from tools.link_audit import audit as link_audit
from tools.release import allowed, check_portable_paths, verify, PREFIX, MANIFEST, manifest, gather

class CsvAuditTests(unittest.TestCase):
    def analyze(self,text,delimiter=','):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'demo.csv';p.write_text(text,encoding='utf-8');return csv_audit(p,delimiter)
    def test_complete(self):
        r=self.analyze('id,name\n1,A\n2,B\n');self.assertTrue(r['structural_pass']);self.assertEqual(r['blank_cells_by_column_position'],[0,0])
    def test_duplicate_and_blank(self):
        r=self.analyze('Name, name ,\nAlice,Bob,\n');self.assertFalse(r['structural_pass']);self.assertEqual(r['duplicate_header_positions'],[2]);self.assertEqual(r['blank_header_positions'],[3])
    def test_ragged(self):
        r=self.analyze('a,b\nx\n1,2,3\n4,\n');self.assertEqual(r['invalid_width_rows'],2);self.assertEqual(r['first_invalid_record_numbers'],[1,2]);self.assertEqual(r['blank_cells_by_column_position'],[0,1])
    def test_formula_no_data_exposure(self):
        r=self.analyze('a,b\n=ExamplePrivateCell,-1\n');self.assertEqual(r['formula_like_cells_in_valid_rows'],2);self.assertNotIn('ExamplePrivateCell',json.dumps(r))
    def test_semicolon_bom_multiline(self):
        r=self.analyze('\ufeffa;b\n"first\nsecond";\n',';');self.assertTrue(r['structural_pass']);self.assertEqual(r['data_rows'],1);self.assertEqual(r['blank_cells_by_column_position'],[0,1])
    def test_empty(self):
        with self.assertRaises(ValueError):self.analyze('')
    def test_header_only(self):self.assertFalse(self.analyze('a,b\n')['structural_pass'])
    def test_malformed_quote(self):
        import csv
        with self.assertRaises(csv.Error):self.analyze('a,b\n"unclosed,b\n')
    def test_bad_delimiter(self):
        with self.assertRaises(ValueError): self.analyze('a,b\n1,2\n',':')

class LinkAuditTests(unittest.TestCase):
    def run_case(self,pages):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'site';root.mkdir()
            for name,html in pages.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(html,encoding='utf-8')
            return link_audit(root)
    def test_local_and_external(self):
        r=self.run_case({'index.html':'<a href="pages/a.html?q=1#target">a</a><a href="https://example.com">b</a>','pages/a.html':'<h2 id="target">T</h2>'});self.assertTrue(r['pass']);self.assertEqual(r['local_links_checked'],1);self.assertEqual(r['external_links_not_fetched'],1)
    def test_missing_and_duplicate(self):
        r=self.run_case({'index.html':'<a href="#missing">x</a><img src="not-found.png"><p id="same"></p><p id="same"></p>'});self.assertEqual({i['kind'] for i in r['issues']},{'missing-anchor','missing-target','duplicate-anchor'})
    def test_outside_root(self):
        r=self.run_case({'index.html':'<a href="%2e%2e/out.html">x</a>'});self.assertEqual(r['issues'][0]['kind'],'outside-root')
    def test_encoded_anchor_directory(self):
        r=self.run_case({'index.html':'<a href="/sub/#%D1%8F">x</a>','sub/index.html':'<p id="я">x</p>'});self.assertTrue(r['pass'])
    def test_base_rejected(self):
        r=self.run_case({'index.html':'<base href="/elsewhere/"><a href="x">x</a>'});self.assertEqual(r['issues'][0]['kind'],'base-href-unsupported')
    def test_empty_site(self):self.assertFalse(self.run_case({})['pass'])
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'index.html').write_text('<a href="link.html">x</a>');(p/'real.html').write_text('x')
            try:(p/'link.html').symlink_to(p/'real.html')
            except OSError:self.skipTest('symlinks unsupported')
            self.assertIn('symlink-target',{x['kind'] for x in link_audit(p)['issues']})
    def test_live_docs_tree(self):self.assertTrue(link_audit(ROOT/'docs')['pass'])

class ArchivePortabilityTests(unittest.TestCase):
    def test_reserved_names(self):
        for path in ('docs/AUX.md','docs/COM1.md','docs/nul/x.md','docs/x./file.md','docs/тест.md','docs/white space.md'):
            with self.subTest(path=path):self.assertFalse(allowed(path))
    def test_case_collision(self):
        for paths in (['docs/Test.md','docs/test.md'],['docs/Foo/a.md','docs/foo/b.md'],['docs/x.md','docs/x.md/a.md'],['docs/x.md/a.md','docs/x.md']):
            with self.subTest(paths=paths),self.assertRaises(ValueError):check_portable_paths(paths)
    def test_case_unique(self):check_portable_paths(['docs/a.md','docs/b.md','skills/a/SKILL.md','skills/a/SKILL.ru.md'])
    def test_archive_collision_with_valid_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.zip';data={'docs/A.md':b'a','docs/a.md':b'b'};data[MANIFEST]=manifest(data)
            with zipfile.ZipFile(p,'w') as z:
                for name,raw in data.items():z.writestr(PREFIX+name,raw)
            with self.assertRaisesRegex(ValueError,'collision'):verify(p)
    def test_special_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.zip';info=zipfile.ZipInfo(PREFIX+'docs/a.md');info.create_system=3;info.external_attr=(stat.S_IFIFO|0o644)<<16
            with zipfile.ZipFile(p,'w') as z:z.writestr(info,b'')
            with self.assertRaisesRegex(ValueError,'unsafe'):verify(p)
    def test_release_gather_pass(self):self.assertIn('tools/csv_audit.py',gather(ROOT))

class SeparateRouterEvaluationTests(unittest.TestCase):
    def test_separate_fixture_disjoint(self):
        base=json.loads((ROOT/'examples/router-cases.json').read_text(encoding='utf-8'))
        extra=json.loads((ROOT/'examples/router-unseen-cases.json').read_text(encoding='utf-8'))
        self.assertEqual(len(extra),32)
        self.assertFalse({x['query'].casefold() for x in base}&{x['query'].casefold() for x in extra})
    def test_recorded_evaluation_reproducible(self):
        from tools.evaluate_router import evaluate
        cases=json.loads((ROOT/'examples/router-unseen-cases.json').read_text(encoding='utf-8'))
        entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
        recorded=json.loads((ROOT/'examples/router-unseen-results.json').read_text(encoding='utf-8'))
        actual=evaluate(cases,entries,1,engine="legacy")
        for k in ('cases','top1','top3','rows'):self.assertEqual(actual[k],recorded[k])

if __name__=='__main__':unittest.main()
