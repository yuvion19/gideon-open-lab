import json
from pathlib import Path
import re
import unittest
from tools import control_center as cc, lab, workflow_recipe, mcp_inventory
from tools.mcp_schemas import TOOLS

ROOT=Path(__file__).resolve().parents[1]

class ControlCenterTests(unittest.TestCase):
    def test_snapshot_matches_existing_modules(self):
        data=cc.snapshot()
        recipes,tools=workflow_recipe.load()
        self.assertEqual(data['recipes'],recipes)
        self.assertEqual(data['counts']['commands'],len(lab.COMMANDS))
        self.assertEqual(data['counts']['tools'],len(tools))
        self.assertEqual(data['mcp'],mcp_inventory.inventory('demo',{'tools':TOOLS})['tools'])
        self.assertEqual(len(data['profiles']),7)
        self.assertEqual(len(data['previews']),12)
    def test_reference_evidence(self):
        from tools import source_evidence
        data=cc.snapshot()
        recipes,tools=workflow_recipe.load()
        pins=source_evidence.load()
        self.assertEqual(set(data['reference_evidence']),set(tools))
        self.assertEqual(data['approvals'],list(workflow_recipe.APPROVALS))
        self.assertEqual(data['reference_counts'],{'reviewed':26,'pending':29,'pinned':12})
        for name,row in tools.items():
            ref=data['reference_evidence'][name]
            self.assertEqual(ref['pin'],pins.get(name))
            for key in ('name','url','status','license_review','runtime_test','license_id','license_source','license_checked','license_scope'):
                self.assertEqual(ref[key],row.get(key))
        for name in ('Semgrep','Natron'):
            self.assertEqual(data['reference_evidence'][name]['license_review'],'pending')
            self.assertIsNone(data['reference_evidence'][name]['license_id'])
    def test_resource_previews(self):
        data=cc.snapshot()
        self.assertEqual(set(data['waves']),{f'{n}:{a}' for n in (1,2,4) for a in (0,1)})
        for key,row in data['waves'].items():
            workers,approved=map(int,key.split(':'))
            self.assertTrue(row['preview'])
            self.assertFalse(row['external_actions'])
            self.assertFalse(row['resource_reservations'])
            self.assertTrue(all(len(w)<=workers for w in row['waves']))
            self.assertTrue(all(r['slots']<=2 for r in row['wave_resources']))
            self.assertEqual(row['jobs']['evaluate']['status'],'planned' if approved else 'approval_required')
    def test_generated_document(self):
        html=cc.render()
        self.assertEqual(html,cc.render())
        self.assertEqual(html,(ROOT/'docs/control-center.html').read_text(encoding='utf-8'))
        raw=re.search(r'<script id="data" type="application/json">(.*?)</script>',html,re.S).group(1)
        self.assertEqual(json.loads(raw),cc.snapshot())
        self.assertNotIn('<',raw)
        self.assertIn('sandbox=""',html)
        self.assertIn("default-src 'none'",html)
        self.assertIn('control-center.html',(ROOT/'docs/index.html').read_text(encoding='utf-8'))
