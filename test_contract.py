import unittest
from copy import deepcopy
from judge import reconcile, decide, eligible

class Contract(unittest.TestCase):
    def test_exact_inventory(self):
        expected=['a','b']
        ok=[['a','PASS'],['b','PASS']]
        self.assertEqual(decide(expected,ok[::-1]),'PASS')
        for bad in ([],ok[:1],ok[:1]*2,ok+ok[:1],ok+[['z','PASS']],
                    [['a','PASS'],['b','SKIP']]):
            self.assertEqual(decide(expected,bad),'HOLD')
        self.assertEqual(decide(expected,[['a','FAIL']]),'FAIL')
        self.assertEqual(decide([],[]),'HOLD')

    def test_watched_absence(self):
        self.assertTrue(eligible({'source':1,'override':None},{'source':1,'noise':4}))
        self.assertFalse(eligible({'source':1,'override':None},{'source':1,'override':0}))
        self.assertFalse(eligible({'source':1},{'source':2}))

    def test_join(self):
        from pathlib import Path
        import json
        r=json.loads(Path('sample.json').read_text())
        self.assertTrue(reconcile(r[::-1]))
        for key in ('receipt','ticket','duplicate','stale','outcome','method','actor','revision','lost'):
            b=deepcopy(r)
            if key=='receipt': b[0]['source'],b[1]['source']=b[1]['source'],b[0]['source']
            if key=='ticket': b[0]['ticket'],b[1]['ticket']=b[1]['ticket'],b[0]['ticket']
            if key=='duplicate': b[2]=b[1]
            if key=='stale': b[2]['source']['evidence']['revision']='v1'
            if key=='outcome': b[0]['advice']['verdict']='PASS'
            if key=='method': b[1]['source']['evidence']['plan']['root']['selected']='small'
            if key=='actor': b[0]['actor']='worker'
            if key=='revision': b[0]['revision']='old'
            if key=='lost': b.pop()
            self.assertFalse(reconcile(b),key)

    def test_one_ticket_cannot_stand_for_two_reviews(self):
        from pathlib import Path
        import json
        from judge import digest
        r=json.loads(Path('sample.json').read_text())
        self.assertTrue(reconcile(r))
        # Three rows whose outcomes stay distinct, with two of them carrying one ticket id throughout.
        b=deepcopy(r)
        row=b[1]
        row['ticket']=row['source']['ticket']=row['source']['evidence']['ticket']=b[0]['ticket']
        row['advice']['reference']['sha256']=digest(row['source'])
        self.assertEqual({x['advice']['verdict'] for x in b},{'PASS','FAIL','HOLD'})
        self.assertEqual(len({x['ticket'] for x in b}),2)
        self.assertFalse(reconcile(b))
