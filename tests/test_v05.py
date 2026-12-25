import json
from pathlib import Path
import unittest
from tools.skill_router import ROOT, route, recommend, legacy_route, validate_rules, load_rules
from tools.evaluate_router import evaluate
from tools.router_widget import script

class RouterV05(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries=json.loads((ROOT/'catalog/skills.json').read_text(encoding='utf-8'))
        cls.rules=load_rules()
    def test_registry(self): validate_rules(self.rules,self.entries)
    def test_invalid_pattern(self):
        for p in ['*','a*','bad?','a-b','', 'UPPER']:
            bad=dict(self.rules,hyperflow=[p])
            with self.subTest(p=p),self.assertRaises(ValueError):validate_rules(bad,self.entries)
    def test_missing_rule(self):
        bad=dict(self.rules);bad.pop('hyperflow')
        with self.assertRaises(ValueError):validate_rules(bad,self.entries)
    def test_duplicate_pattern(self):
        with self.assertRaises(ValueError):validate_rules(dict(self.rules,hyperflow=['context','context']),self.entries)
    def test_prefix_russian(self):
        self.assertEqual(route('Нейросети для видеокарты',self.entries)[0]['name'],'local-ai-fit')
    def test_unicode_normalization(self):
        self.assertEqual(route('ＭＣＰ',self.entries),route('mcp',self.entries))
    def test_yo(self):
        self.assertEqual(route('критерии приёмки',self.entries),route('критерии приемки',self.entries))
    def test_whole_word(self):self.assertEqual(route('mcpxyz',self.entries),[])
    def test_multi_concept_required(self):
        self.assertNotIn('static-link-audit',[x['name'] for x in route('nonexistent',self.entries)])
    def test_no_match(self):
        self.assertEqual(recommend('Что приготовить на ужин?',self.entries),{'status':'no-match','ranked':[],'automatic_action':False})
    def test_weak(self):self.assertEqual(recommend('package',self.entries)['status'],'weak')
    def test_ambiguous(self):
        r=recommend('3d',self.entries);self.assertEqual(r['status'],'weak');self.assertFalse(r['automatic_action'])
        r=recommend('Our documentation navigation points to nonexistent local pages',self.entries,1);self.assertEqual(r['status'],'ambiguous');self.assertEqual(len(r['ranked']),1)
    def test_suggested(self):
        r=recommend('keyboard accessibility WCAG',self.entries);self.assertEqual(r['status'],'suggested');self.assertFalse(r['automatic_action'])
    def test_bounds(self):
        for n in (0,-1,26):
            with self.assertRaises(ValueError):recommend('mcp',self.entries,n)
        with self.assertRaises(ValueError):recommend('x'*4001,self.entries)
    def test_determinism(self):
        self.assertEqual(recommend('backup restore',self.entries),recommend('backup restore',list(reversed(self.entries))))
    def test_script_escapes(self):
        entries=[dict(e,title='</script><script>unexpected</script>') if e['name']=='hyperflow' else e for e in self.entries]
        self.assertNotIn('</script>',script(entries,self.rules))
    def test_results_reproducible(self):
        records=json.loads((ROOT/'examples/router-v05-results.json').read_text(encoding='utf-8'))
        seen=set()
        for name,engines in records.items():
            cases=json.loads((ROOT/f'examples/{name}.json').read_text(encoding='utf-8'))
            queries={c['query'].casefold() for c in cases};self.assertFalse(seen&queries);seen|=queries
            for engine,expected in engines.items():
                actual=evaluate(cases,self.entries,1,engine=engine)
                for key in ('cases','top1','top3'):self.assertEqual(actual[key],expected[key])
                for row,saved in zip(actual['rows'],expected['rows']):
                    for key in row:self.assertEqual(row[key],saved[key])
                    if engine=='hybrid':self.assertEqual(recommend(row['query'],self.entries,3)['status'],saved['status'])
    def test_invalid_engine(self):
        with self.assertRaises(ValueError):evaluate([dict(query='mcp',lang='en',expected='mcp-integration-review')],self.entries,1,engine='bad')

if __name__=='__main__':unittest.main()
