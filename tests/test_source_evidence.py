import copy
import unittest
from tools import source_evidence as se
from tools.workflow_recipe import load

class SourceEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.rows=list(se.load().values())
        _,self.catalog=load()
    def test_pins(self):
        self.assertEqual(len(self.rows),12)
        self.assertEqual(sum(r['review']=='source-reviewed' for r in self.rows),10)
        self.assertEqual({r['name'] for r in self.rows if r['review']=='pending'},{'Semgrep','Natron'})
        se.validate(self.rows,self.catalog)
    def test_bad_evidence(self):
        for field,value in [('commit','main'),('license_sha256','bad'),('git_blob','a'*39),('path','../LICENSE'),('source','https://example.com/LICENSE'),('checked','yesterday'),('name','missing'),('review','approved'),('spdx','NOASSERTION')]:
            rows=copy.deepcopy(self.rows)
            i=next(i for i,r in enumerate(rows) if r['review']=='source-reviewed')
            rows[i][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                se.validate(rows,self.catalog)
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            se.validate(self.rows+[self.rows[0]],self.catalog)
    def test_pending_not_promoted(self):
        row=next(r for r in self.rows if r['review']=='pending')
        with self.assertRaises(ValueError):
            se.validate([dict(row,review='source-reviewed')],self.catalog)

if __name__=='__main__':
    unittest.main()
