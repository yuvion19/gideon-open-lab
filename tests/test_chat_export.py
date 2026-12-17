import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tools.chat_export import ROOT, export_prompt
from tools.install_pack import load_packs


class ChatExportTests(unittest.TestCase):
    def test_exact_skill_and_task(self):
        text = export_prompt(['hyperflow'])
        self.assertIn((ROOT/'skills/hyperflow/SKILL.md').read_text(encoding='utf-8').strip(), text)
        self.assertIn('Acceptance checks:', text)
        self.assertIn('Apache-2.0', text)

    def test_russian(self):
        text = export_prompt(['hyperflow'], lang='ru')
        self.assertIn((ROOT/'skills/hyperflow/SKILL.ru.md').read_text(encoding='utf-8').strip(), text)
        self.assertIn('Критерии проверки:', text)

    def test_packs_and_order(self):
        for row in load_packs():
            for lang in ('en', 'ru'):
                with self.subTest(pack=row['name'], lang=lang):
                    text = export_prompt(pack=row['name'], lang=lang)
                    offsets = [text.index('## '+name+'\n') for name in row['skills']]
                    self.assertEqual(offsets, sorted(offsets))
                    self.assertEqual(text, export_prompt(pack=row['name'], lang=lang))

    def test_exact_budget(self):
        text = export_prompt(['hyperflow'])
        self.assertEqual(text, export_prompt(['hyperflow'], max_chars=len(text)))
        with self.assertRaisesRegex(ValueError, 'budget exceeded'):
            export_prompt(['hyperflow'], max_chars=len(text)-1)

    def test_invalid_selection(self):
        for kwargs in ({}, {'skills':['hyperflow'], 'pack':'starter'}, {'pack':'not-known'}, {'skills':['../LICENSE']}, {'skills':['hyperflow','hyperflow']}, {'skills':['not-known']}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                export_prompt(**kwargs)

    def test_invalid_options(self):
        for kwargs in ({'lang':'xx'}, {'max_chars':0}, {'max_chars':100001}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                export_prompt(['hyperflow'], **kwargs)

    def test_unsafe_skill_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'catalog').mkdir()
            (root/'catalog/skills.json').write_text('[{"name":"hyperflow"}]', encoding='utf-8')
            (root/'skills/hyperflow').mkdir(parents=True)
            outside = root/'private.txt'
            outside.write_text('private sentinel', encoding='utf-8')
            try:
                (root/'skills/hyperflow/SKILL.md').symlink_to(outside)
            except OSError:
                self.skipTest('symlinks unavailable')
            with self.assertRaisesRegex(ValueError, 'unsafe'):
                export_prompt(['hyperflow'], root=root)

    def test_cli_utf8_and_diagnostics(self):
        result = subprocess.run([sys.executable, str(ROOT/'tools/chat_export.py'), '--skill', 'hyperflow', '--lang', 'ru'], capture_output=True, check=True)
        self.assertEqual(result.stdout.decode('utf-8'), export_prompt(['hyperflow'], lang='ru'))
        self.assertIn(b'not model tokens', result.stderr)

    def test_cli_budget_failure_has_no_partial_prompt(self):
        result = subprocess.run([sys.executable, str(ROOT/'tools/chat_export.py'), '--pack', 'starter', '--max-chars', '1'], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b'')
        self.assertIn(b'budget exceeded', result.stderr)
