"""Development checks using public, synthetic examples. No model is run."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tools.evaluate_router import evaluate
from tools.skill_router import recommend

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class WorkflowExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load("catalog/skills.json")

    def test_title_fixtures_are_labeled_for_the_evaluation_cli(self):
        cases = load("examples/router-v10-cases.json")
        entries = {item["name"]: item for item in self.entries}
        for case in cases:
            field = {"en": "title", "ru": "title_ru"}[case["lang"]]
            self.assertEqual(entries[case["expected"]][field], case["query"])
        result = evaluate(cases, self.entries, repeats=1)
        self.assertEqual((result["cases"], result["top1"]), (120, 120))

    def test_workflow_requests_and_unrelated_controls(self):
        cases = load("examples/router-workflows.json")
        self.assertGreaterEqual(len(cases), 28)
        self.assertEqual({row["lang"] for row in cases}, {"ru", "en"})
        for case in cases:
            with self.subTest(query=case["query"]):
                result = recommend(case["query"], self.entries, 3)
                self.assertIs(result["automatic_action"], False)
                if case["expected"] is None:
                    self.assertEqual(result["status"], "no-match")
                    self.assertEqual(result["ranked"], [])
                else:
                    self.assertEqual(result["status"], "suggested")
                    self.assertEqual(result["ranked"][0]["name"], case["expected"])

    def test_mixed_intent_still_requires_a_choice(self):
        result = recommend("Проверь код на ошибки в репозитории", self.entries)
        self.assertFalse(result["automatic_action"])
        self.assertEqual({"code-review", "repository-onboarding"},
                         {row["name"] for row in result["ranked"][:2]})

    def test_quickstart_fits_the_documented_budget(self):
        args = ["tools/context_budget.py", "docs/quickstart.md", "docs/recipes.md",
                "--max-chars", "12000"]
        guide = (ROOT / "docs/quickstart.md").read_text(encoding="utf-8")
        self.assertIn("python " + " ".join(args), guide)
        result = subprocess.run([sys.executable, *args], cwd=ROOT, timeout=15,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
