import hashlib
import json
import shutil
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from html.parser import HTMLParser
from tools.check import ROOT, check, safe_url
from tools.skill_router import route
from tools.build_site import render, safe_url as site_url
from tools.release import allowed, build, verify, PREFIX, MANIFEST
from tools.install_skill import install

class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=[]; self.hrefs=[]; self.copy_targets=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a: self.ids.append(a['id'])
        if 'href' in a: self.hrefs.append(a['href'])
        if 'data-copy' in a: self.copy_targets.append(a['data-copy'])

class V02Tests(unittest.TestCase):
    def setUp(self):
        self.entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
    def test_router_ru(self):
        self.assertIn('hyperflow',[x['name'] for x in route('контекст токены',self.entries)])
    def test_router_en(self):
        self.assertEqual(route('regression test fixture',self.entries)[0]['name'],'test-design')
    def test_router_no_match(self):
        self.assertEqual(route('zzzz123987',self.entries),[])
    def test_router_deterministic(self):
        self.assertEqual(route('test code',self.entries),route('test code',list(reversed(self.entries))))
    def test_router_bounds(self):
        for n in (0,-1,26):
            with self.assertRaises(ValueError): route('test',self.entries,n)
    def test_router_no_empty_token_match(self):
        self.assertEqual(route('test',[{'keywords':['--'],'name':'bad','title':'Bad','title_ru':'Bad'}]),[])
    def test_site_reproducible(self):
        self.assertEqual(render(ROOT),(ROOT/'docs/index.html').read_text(encoding='utf-8'))
    def test_site_local_links_and_copy_targets(self):
        p=SiteParser();p.feed(render(ROOT))
        self.assertEqual(len(p.ids),len(set(p.ids)))
        self.assertEqual(len(p.copy_targets),len(self.entries))
        self.assertTrue(all(x in p.ids for x in p.copy_targets))
        for link in p.hrefs:
            if link.startswith('#'): self.assertIn(link[1:],p.ids)
            elif link in ('starter.html','studio.html','control-center.html'): self.assertTrue((ROOT/'docs'/link).is_file())
            else: self.assertTrue(link.startswith('https://'),link)
    def test_url_rejected(self):
        for u in ('javascript:alert(1)','http://example.org','https://a:b@example.org','https://[bad','https://example.org bad',None):
            self.assertFalse(safe_url(u))
        with self.assertRaises(ValueError): site_url('javascript:alert(1)')
    def test_bad_catalog_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'catalog').mkdir();(p/'catalog/tools.json').write_text('[{"name":[],"url":3}]')
            self.assertIn('invalid catalog name',check(p))
    def test_bad_registry_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'catalog').mkdir();(p/'catalog/skills.json').write_text('[{"name":[]}]')
            self.assertIn('invalid registry row',check(p))
    def test_bad_skill_duplicate_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'skills/x';p.mkdir(parents=True);(p/'SKILL.md').write_text('---\nname: x\nname: x\n---\nbody')
            self.assertTrue(any('duplicate metadata' in e for e in check(Path(tmp))))
    def test_archive_path_safety(self):
        for p in ('../secret','docs/../../secret','/etc/passwd','docs/a\\b.md','docs//a.md','docs/./a.md','private.py','docs/.secret.md','docs/a.exe','C:/secret'):
            self.assertFalse(allowed(p),p)
        self.assertTrue(allowed('docs/index.html'))
        self.assertTrue(allowed('.github/workflows/check.yml'))
    def test_release_reproducibility_and_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a.zip';b=Path(tmp)/'b.zip';build(ROOT,a);build(ROOT,b)
            self.assertEqual(hashlib.sha256(a.read_bytes()).digest(),hashlib.sha256(b.read_bytes()).digest())
            self.assertGreater(verify(a),40)
            with self.assertRaises(FileExistsError): build(ROOT,a)
    def test_release_rejects_tampered_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a.zip';build(ROOT,a);b=Path(tmp)/'b.zip'
            with zipfile.ZipFile(a) as z, zipfile.ZipFile(b,'w') as w:
                for i in z.infolist(): w.writestr(i,b'tampered' if i.filename==PREFIX+'README.md' else z.read(i))
            with self.assertRaisesRegex(ValueError,'manifest'): verify(b)
    def test_release_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a.zip'
            with zipfile.ZipFile(a,'w') as z: z.writestr(PREFIX+'../escape.md','bad')
            with self.assertRaisesRegex(ValueError,'path'): verify(a)
    def test_release_rejects_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a.zip'
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',UserWarning)
                with zipfile.ZipFile(a,'w') as z: z.writestr(PREFIX+'README.md','a');z.writestr(PREFIX+'README.md','b')
            with self.assertRaisesRegex(ValueError,'duplicate'): verify(a)
    def test_release_excludes_private_local_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp)/'src';shutil.copytree(ROOT,r,ignore=shutil.ignore_patterns('__pycache__','local-skills'))
            p=r/'local-skills';p.mkdir();(p/'not-for-release.md').write_text('not public')
            a=Path(tmp)/'a.zip';build(r,a)
            with zipfile.ZipFile(a) as z: self.assertFalse(any('local-skills/' in x for x in z.namelist()))
    def test_release_rejects_unapproved_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp)/'src';shutil.copytree(ROOT,r,ignore=shutil.ignore_patterns('__pycache__','local-skills'));(r/'private.txt').write_text('not public')
            with self.assertRaisesRegex(ValueError,'unapproved'): build(r,Path(tmp)/'a.zip')
    def test_release_rejects_stale_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp)/'src';shutil.copytree(ROOT,r,ignore=shutil.ignore_patterns('__pycache__','local-skills'))
            (r/'docs/index.html').write_text('stale')
            with self.assertRaisesRegex(ValueError,'stale'): build(r,Path(tmp)/'a.zip')
    def test_installer_rejects_symlink_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'root').mkdir()
            try: (p/'root/skills').symlink_to(ROOT/'skills',target_is_directory=True)
            except OSError: self.skipTest('symlinks unsupported')
            with self.assertRaises(ValueError): install('hyperflow',p/'target',root=p/'root')

if __name__=='__main__': unittest.main()
