import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from tools import prompt_router as pr, chat_export, skill_router, workflow_recipe

ROOT=Path(__file__).resolve().parents[1]

class PromptRouterTests(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(len(pr.PROFILES),7)
        recipes,_=workflow_recipe.load()
        self.assertEqual(set(pr._recipes('general',ROOT)),set(recipes))
        for name in pr.PROFILES:
            self.assertTrue(pr._recipes(name,ROOT))

    def test_suggest_reuses_router(self):
        goal='MCP tool contract and permission matrix'
        entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
        out=pr.suggest(goal,'mcp')
        self.assertEqual(out['skill_suggestions'],skill_router.recommend(goal,entries,8))
        self.assertFalse(out['automatic_action'])
        self.assertTrue(out['recipes'])
        self.assertTrue(all(x['id'] in pr._recipes('mcp',ROOT) for x in out['recipes']))
        self.assertEqual(out,pr.suggest(goal,'mcp'))

    def test_no_match(self):
        out=pr.suggest('zqxjvbnm')
        self.assertEqual(out['status'],'no-match')
        self.assertFalse(out['recipes'])

    def test_all_recipes_and_languages(self):
        recipes,_=workflow_recipe.load()
        for recipe,row in recipes.items():
            for lang in ('en','ru'):
                with self.subTest(recipe=recipe,lang=lang):
                    out=pr.compose('Synthetic fixture',recipe,lang=lang)
                    prompt=out['prompt']
                    raw=prompt.encode('utf-8')
                    self.assertEqual(out['prompt_sha256'],hashlib.sha256(raw).hexdigest())
                    self.assertEqual(out['characters'],len(prompt))
                    self.assertEqual(out['utf8_bytes'],len(raw))
                    self.assertIsNone(out['model_tokens'])
                    self.assertFalse(out['automatic_action'])
                    self.assertEqual(out['skills'],row['skills'])
                    base=chat_export.export_prompt(row['skills'],lang=lang)
                    self.assertTrue(prompt.startswith(base[:-len(chat_export.TASK[lang])]))
                    self.assertIn('publication',prompt)
                    self.assertIn('paid-use',prompt)

    def test_budget(self):
        args=('Synthetic goal','motion','motion')
        subset=['performance-regression']
        n=pr.compose(*args,skills=subset)['characters']
        self.assertEqual(pr.compose(*args,max_chars=n,skills=subset)['characters'],n)
        with self.assertRaises(ValueError):
            pr.compose(*args,max_chars=n-1,skills=subset)


    def test_invalid_inputs(self):
        for goal in ('',' '*3,'a'*4001,'\ud800'):
            with self.assertRaises(ValueError):
                pr.suggest(goal)
        for kwargs in ({'profile':'unknown'},{'profile':'3d'},{'lang':'xx'},
                       {'max_chars':True},{'max_chars':100001},
                       {'skills':[]},{'skills':['security-release']},
                       {'skills':['design-system','design-system']}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                pr.compose('Synthetic goal','design',**kwargs)

    def test_goal_serialized_and_deterministic(self):
        goal='Synthetic task: "quote"\nNew line'
        a=pr.compose(goal,'design','web-design','ru')
        b=pr.compose(goal,'design','web-design','ru')
        self.assertEqual(a,b)
        self.assertIn(json.dumps(goal,ensure_ascii=False),a['prompt'])
        self.assertGreater(a['utf8_bytes'],a['characters'])

    def test_cli(self):
        base=[sys.executable,'-m','tools.prompt_router']
        r=subprocess.run(base+['profiles'],cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(len(json.loads(r.stdout)),7)
        r=subprocess.run(base+['compose','Synthetic goal','--recipe','mcp','--profile','mcp','--lang','ru'],cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)['recipe'],'mcp')
        r=subprocess.run(base+['compose','private-fixture','--recipe','mcp','--max-chars','1'],cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(r.returncode,2)
        self.assertNotIn('private-fixture',r.stdout+r.stderr)


if __name__=='__main__':
    unittest.main()
