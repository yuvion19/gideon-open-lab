"""Exercise the complete bilingual catalog through the public installers."""
import json
from pathlib import Path
import tempfile
import unittest

from tools.install_pack import install_pack, load_packs
from tools.install_skill import ROOT, install, project_target


class CatalogInstallationTests(unittest.TestCase):
    def assert_installed_source(self, destination, name, lang):
        source_name='SKILL.ru.md' if lang=='ru' else 'SKILL.md'
        self.assertEqual((destination/'SKILL.md').read_bytes(),
                         (ROOT/'skills'/name/source_name).read_bytes())
        self.assertEqual({path.name for path in destination.iterdir()},
                         {'SKILL.md','LICENSE','NOTICE'})
        for notice in ('LICENSE','NOTICE'):
            self.assertEqual((destination/notice).read_bytes(),(ROOT/notice).read_bytes())

    def test_every_registered_skill_installs_in_both_languages(self):
        entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
        for lang in ('en','ru'):
            with tempfile.TemporaryDirectory() as tmp:
                target=Path(tmp)/'skills'
                for entry in entries:
                    with self.subTest(skill=entry['name'],lang=lang):
                        destination=install(entry['name'],target,False,lang=lang)
                        self.assertFalse(destination.exists())
                        self.assertEqual(install(entry['name'],target,True,lang=lang),destination)
                        self.assert_installed_source(destination,entry['name'],lang)
                self.assertEqual({path.name for path in target.iterdir()},
                                 {entry['name'] for entry in entries})

    def test_new_packs_install_through_both_project_profiles(self):
        packs={pack['name']:pack for pack in load_packs()}
        for name in ('cross-browser-web','reliable-workflows'):
            for client in ('codex','claude-code'):
                for lang in ('en','ru'):
                    with self.subTest(pack=name,client=client,lang=lang),tempfile.TemporaryDirectory() as tmp:
                        target=project_target(client,Path(tmp))
                        planned=install_pack(name,target,lang=lang)
                        self.assertFalse(target.exists(), 'Preview must not create the target')
                        destinations=install_pack(name,target,True,lang)
                        self.assertEqual(destinations,planned)
                        self.assertEqual([path.name for path in destinations],packs[name]['skills'])
                        for destination in destinations:
                            self.assert_installed_source(destination,destination.name,lang)


if __name__=='__main__':
    unittest.main()
