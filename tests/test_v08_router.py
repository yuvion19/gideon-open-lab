"""Development regressions for newly added domains; not an unseen benchmark."""
import json
import unittest
from pathlib import Path

from tools.skill_router import recommend

ROOT = Path(__file__).resolve().parents[1]


class WorkflowRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = json.loads((ROOT / 'catalog/skills.json').read_text(encoding='utf-8'))

    def test_labeled_workflow_regressions(self):
        cases = json.loads((ROOT / 'examples/router-v08-cases.json').read_text(encoding='utf-8'))
        for case in cases:
            with self.subTest(query=case['query']):
                result = recommend(case['query'], self.entries, 3)
                top = result['ranked'][0]['name'] if result['ranked'] else None
                self.assertEqual(top, case['expected'])
                self.assertIs(result['automatic_action'], False)

    def test_unrelated_scenario_or_scene_is_not_a_3d_scene(self):
        for query in ('Проверка сценариев', 'Проверка сценария входа',
                      'Составь матрицу браузеров для проверки основных сценариев.',
                      'Validate a crime scene report',
                      'Validate scene transitions in a theatre performance'):
            with self.subTest(query=query):
                names = [row['name'] for row in recommend(query, self.entries, 25)['ranked']]
                self.assertNotIn('3d-scene-validation', names)

    def test_power_source_is_not_factual_evidence(self):
        for query in ('Проверка источника питания ноутбука', 'Verify the power source'):
            with self.subTest(query=query):
                names = [row['name'] for row in recommend(query, self.entries, 25)['ranked']]
                self.assertNotIn('source-verification', names)

    def test_russian_3d_cue_keeps_scene_validation_available(self):
        for query in ('Проверь 3д сцену', 'Проверка 3D сцены'):
            with self.subTest(query=query):
                self.assertEqual(recommend(query, self.entries, 3)['ranked'][0]['name'],
                                 '3d-scene-validation')


if __name__ == '__main__':
    unittest.main()
