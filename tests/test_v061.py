"""Regression coverage for Git-friendly release packaging."""
import tempfile
import unittest
import zipfile
from pathlib import Path
from tools.check import ROOT
from tools.release import allowed, build, verify, PREFIX


class GitDistributionTests(unittest.TestCase):
    def test_release_allows_only_intended_git_metadata(self):
        self.assertTrue(allowed('.gitattributes'))
        for path in ('.git/config', '.git/HEAD', '.git-credentials', '.gitmodules', '.env'):
            with self.subTest(path=path):
                self.assertFalse(allowed(path))

    def test_git_attributes_in_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'release.zip'
            build(ROOT, archive)
            with zipfile.ZipFile(archive) as z:
                self.assertEqual(z.read(PREFIX + '.gitattributes'), b'* text=auto eol=lf\n')
            self.assertGreater(verify(archive), 0)


if __name__ == '__main__':
    unittest.main()
