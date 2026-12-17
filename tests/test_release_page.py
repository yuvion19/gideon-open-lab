import base64
import hashlib
from pathlib import Path
import re
import tempfile
import unittest
import zipfile

from tools.release import ROOT_FILES, PREFIX, MANIFEST, manifest
from tools.release_page import build_page, inspect_archive, render_page


class ReleasePageTests(unittest.TestCase):
    def fixture(self, path, version=b'0.7.0-rc.1\n', corrupt=False):
        names = ROOT_FILES | {'catalog/tools.json', 'catalog/skills.json', 'docs/index.html'}
        files = {name: b'fixture\n' for name in names}
        files['VERSION'] = version
        files[MANIFEST] = manifest(files)
        if corrupt:
            files['README.md'] = b'changed'
        with zipfile.ZipFile(path, 'w') as archive:
            for name, raw in sorted(files.items()):
                archive.writestr(PREFIX + name, raw)
        return len(files) - 1

    def test_exact_bytes_and_deterministic_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'source.zip'
            count = self.fixture(path)
            raw, version, n, digest = inspect_archive(path)
            self.assertEqual(raw, path.read_bytes())
            self.assertEqual((version, n, digest), ('0.7.0-rc.1', count, hashlib.sha256(raw).hexdigest()))
            html = render_page(path)
            self.assertEqual(html, render_page(path))
            embedded = re.search(r'<script id="archive-data" type="application/octet-stream">(.*?)</script>', html, re.S)
            self.assertIsNotNone(embedded)
            self.assertEqual(base64.b64decode(embedded.group(1)), raw)
            self.assertIn('data-sha="' + digest + '"', html)
            self.assertIn('download="GIDEON-Open-Lab-v0.7.0-rc.1.zip" hidden', html)
            self.assertNotIn('fetch(', html)

    def test_refuse_tampered_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'source.zip'
            self.fixture(p, corrupt=True)
            out = p.with_suffix('.html')
            with self.assertRaisesRegex(ValueError, 'manifest'):
                build_page(p, out)
            self.assertFalse(out.exists())

    def test_refuse_unsafe_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'source.zip'
            self.fixture(p, version=b'</script>')
            with self.assertRaisesRegex(ValueError, 'version'):
                render_page(p)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'source.zip'
            self.fixture(p)
            out = p.with_suffix('.html')
            build_page(p, out)
            before = out.read_bytes()
            with self.assertRaises(FileExistsError):
                build_page(p, out)
            self.assertEqual(out.read_bytes(), before)

    def test_invalid_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'source.zip'
            self.fixture(p)
            out = p.with_suffix('.txt')
            with self.assertRaisesRegex(ValueError, 'extension'):
                build_page(p, out)
            self.assertFalse(out.exists())

    def test_symlink_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'source.zip'
            self.fixture(p)
            alias = Path(tmp) / 'alias.zip'
            try:
                alias.symlink_to(p)
            except OSError:
                self.skipTest('symlinks unsupported')
            with self.assertRaisesRegex(ValueError, 'non-symlink'):
                inspect_archive(alias)


if __name__ == '__main__':
    unittest.main()
