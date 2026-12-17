"""macOS path alias regressions; simulated on every symlink-capable runner."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tools.install_skill import checked_target, install, project_target
from tools.install_pack import install_pack


class DarwinAliasTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.alias = self.root / 'var'
        self.canonical = self.root / 'private' / 'var'
        self.canonical.mkdir(parents=True)
        try:
            self.alias.symlink_to(Path('private') / 'var', target_is_directory=True)
        except OSError:
            self.skipTest('symlinks unsupported')
        platform = patch('tools.install_skill.sys.platform', 'darwin')
        aliases = patch('tools.install_skill.DARWIN_PATH_ALIASES', {self.alias: self.canonical})
        for mock in (platform, aliases):
            mock.start()
            self.addCleanup(mock.stop)

    def test_exact_system_alias_dry_run(self):
        path = self.alias / 'project' / 'skills'
        self.assertEqual(install('hyperflow', path), self.canonical / 'project/skills/hyperflow')
        self.assertFalse(path.exists())

    def test_exact_system_alias_project_install(self):
        project = self.alias / 'project'
        project.mkdir()
        target = project_target('codex', project)
        dest = install('hyperflow', target, True)
        self.assertEqual(dest, self.canonical / 'project/.agents/skills/hyperflow')
        self.assertTrue((dest / 'SKILL.md').is_file())
        with self.assertRaises(FileExistsError):
            install('hyperflow', self.alias / 'project/.agents/skills', True)

    def test_pack_alias(self):
        destinations = install_pack('starter', self.alias / 'skills', True, 'ru')
        self.assertEqual(len(destinations), 5)
        self.assertTrue(all(d.parent == self.canonical / 'skills' for d in destinations))

    def test_unexpected_alias_target_rejected(self):
        self.alias.unlink()
        elsewhere = self.root / 'elsewhere'
        elsewhere.mkdir()
        self.alias.symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(ValueError):
            checked_target(self.alias / 'skills')
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_nested_link_rejected_after_rewrite(self):
        elsewhere = self.root / 'elsewhere'
        elsewhere.mkdir()
        (self.canonical / 'nested').symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(ValueError):
            install_pack('starter', self.alias / 'nested/skills', True)
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_unlisted_alias_rejected(self):
        other = self.root / 'other'
        other.symlink_to(self.canonical, target_is_directory=True)
        with self.assertRaises(ValueError):
            install('hyperflow', other / 'skills', True)

    def test_alias_not_allowed_on_other_platform(self):
        with patch('tools.install_skill.sys.platform', 'linux'):
            with self.assertRaises(ValueError):
                checked_target(self.alias / 'skills')


if __name__ == '__main__':
    unittest.main()
