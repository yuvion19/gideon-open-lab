import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from tools import workflow_recipe as wr
from tools.build_site import render

class WorkflowRecipeTests(unittest.TestCase):
    def setUp(self):
        self.rows, self.tools = wr.load()
        self.skills = {s['name'] for s in json.loads((wr.ROOT/'catalog/skills.json').read_text(encoding='utf-8'))}
    def test_registry(self):
        self.assertEqual(len(self.rows),12)
        self.assertEqual(len(self.tools),55)
        self.assertEqual(len(self.skills),100)
        self.assertIn('orchestration',self.rows)
    def test_bad_rows(self):
        original=list(self.rows.values())
        for field,value in [('id','../x'),('skills',['missing']),('tools',['missing']),('evidence',['../secret']),('skills',[]),('tools',[1]),('evidence',['same','same'])]:
            rows=copy.deepcopy(original)
            rows[0][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                wr.validate(rows,self.skills,set(self.tools))
    def test_duplicate_and_extra_fields(self):
        rows=list(self.rows.values())
        with self.assertRaises(ValueError):
            wr.validate(rows+[rows[0]],self.skills,set(self.tools))
        with self.assertRaises(ValueError):
            wr.validate([dict(rows[0],command='unsafe')],self.skills,set(self.tools))
    def test_preview_contract(self):
        for name in sorted(self.rows):
            stream=io.StringIO()
            with patch.object(sys,'argv',['recipe',name]),contextlib.redirect_stdout(stream):
                wr.main()
            result=json.loads(stream.getvalue())
            self.assertEqual(result['mode'],'preview-only')
            self.assertEqual(result['approval_required'],list(wr.APPROVALS))
            self.assertEqual(result['id'],name)
            self.assertTrue(all(r['status']=='catalog-only' and r['runtime_test']=='not-run' for r in result['references']))
    def test_catalog_metadata(self):
        page=render()
        for key in ('name="description"','property="og:description"','name="twitter:description"','<title>'):
            self.assertEqual(page.count(key),1)
        self.assertIn('Open-source AI Agent Skills',page)

if __name__=='__main__':
    unittest.main()
