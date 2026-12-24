import sys, os, unittest, json, tempfile, hashlib, shutil
from pathlib import Path
from itertools import product
from copy import deepcopy
from judge import reconcile, digest, eligible

out=Path(sys.argv[1])
base=Path(__file__).resolve().parent/'snapshot'
patrons=base/'package/references/patrons'
sys.path[:0]=[str(base),str(base/'tests'),str(patrons/'horus/scripts'),str(patrons/'lovelace/scripts')]
os.environ['CHIRON_PACKAGE']=str(base/'package')
sys.argv=['worker',str(base/'skills/chiron-constellation')]
import test_loop, test_transport as transport, archimedes, panoptic, parallax
from dispatch import verify

inventory=json.loads(Path('inventory.json').read_text())
reviews=[]
class Capture(tempfile.TemporaryDirectory):
    def __exit__(self,*args):
        session=Path(self.name)/'session'
        try:
            state=json.loads((session/'CanaryBox.json').read_bytes())
            for row in state['ledger']:
                if 'parallax' not in row:
                    continue
                a=row['parallax']
                sha=a['reference']['sha256']
                raw=(session/'refs'/sha).read_bytes()
                assert hashlib.sha256(raw).hexdigest()==sha
                s=json.loads(raw)
                if s['evidence'] is not None:
                    reviews.append(dict(actor=row['actor'],operator=row['operator'],phase=row['phase'],
                                        ticket=row['ticket'],revision=json.loads((session.parent/'manifest.json').read_bytes())['authority'],
                                        advice=a,source=s))
        finally:
            super().__exit__(*args)

class Results(unittest.TextTestResult):
    def addSuccess(self,test):
        super().addSuccess(test)
        rows.append([test.id().removeprefix('__main__.'),'PASS'])

class challenge(unittest.TestCase):
    def watch(self):
        # A revoked approval changes the consumer even if the producer is unchanged.
        histories=list(product([False,True],repeat=3))
        answer=lambda h:h[0] and not h[1]
        with self.assertRaises(archimedes.BlindPair):
            archimedes.decoder(histories,lambda h:h[0],answer)
        table=archimedes.decoder(histories,lambda h:h[:2],answer)
        self.assertEqual(len(table),4)
        for revoked,noise in product([False,True],repeat=2):
            e=panoptic.Epoch('e','v',{'a':(None,'A')})
            for action in ('send','start','finish','ack'):
                kw=dict(passed=True,evidence='observed') if action=='finish' else {}
                e.observe('e','v','a','A',action,**kw)
                if action=='send': e.seal()
            self.assertTrue(e.report()['ascend'])
            current=dict(approval=1,noise=noise)
            if revoked: current['revocation']=1
            if not eligible(dict(approval=1,revocation=None),current): e.invalidate()
            self.assertEqual(e.report()['ascend'],answer((True,revoked,noise)))

    def bound(self):
        for depth in (1,2,7,32,96):
            rule='a'
            for _ in range(depth): rule=('not',rule)
            c=panoptic.Circuit({'y':rule},{'a':False})
            for b in (True,False):
                output,fired=c.update({'a':b})
                self.assertEqual(fired,tuple(range(depth)))
                self.assertEqual(output['y'],b ^ bool(depth%2))
                self.assertEqual(c.update({})[1],())

    def join(self):
        self.assertTrue(reconcile(reviews))
        self.assertTrue(reconcile(reviews[::-1]))

    def mutations(self):
        self.assertTrue(reconcile(reviews))
        for field in ('ticket','source','advice'):
            b=deepcopy(reviews)
            b[0][field],b[1][field]=b[1][field],b[0][field]
            self.assertFalse(reconcile(b))
        b=deepcopy(reviews)
        for field in ('source','advice'):
            b[0][field],b[1][field]=b[1][field],b[0][field]
        self.assertFalse(reconcile(b))
        for name in ('recipient','action','revision','verified','join','hit'):
            b=deepcopy(reviews)
            r=next(x for x in b if x['advice']['verdict']=='PASS')
            r['source']['evidence']['receipts'][0][name]=False
            r['advice']['reference']['sha256']=digest(r['source'])
            self.assertFalse(reconcile(b),name)
        self.assertFalse(reconcile(reviews[:2]+reviews[:1]))

# Preserve every (falsifier, witness) pair. One named run can cover several pairs.
pairs = [(f,k) for f,keys in inventory['falsifiers'].items() for k in keys]
covers = {k:[pair for pair in pairs if pair[1]==k] for _,k in pairs}
selected = archimedes.minimum_suite(pairs, covers)
assert set(selected) <= set(inventory['required'])
reduction = dict(expanded=len(pairs), selected=sorted(selected),
                 aliases=inventory['falsifiers'])
rows=[]
modules=verify(base/'package')
assert len(modules)==12
for name in ['horus','lovelace']:
    assert modules[name]['commit']==inventory['pins'][name]
assert Path(parallax.__file__).resolve()==patrons/'lovelace/scripts/parallax.py'
assert Path(panoptic.__file__).resolve()==patrons/'horus/scripts/panoptic.py'
runner=unittest.TextTestRunner(resultclass=Results,verbosity=2)
for key in inventory['required']:
    transport.TemporaryDirectory=Capture if key.endswith('test_parallax_reaches_ada_and_delivery') else tempfile.TemporaryDirectory
    test=challenge(key.split('.')[1]) if key.startswith('challenge.') else unittest.defaultTestLoader.loadTestsFromName(key)
    result=runner.run(test)
    if result.failures: rows.append([key,'FAIL'])
    elif result.errors or result.skipped: rows.append([key,'HOLD'])
    out.write_text(json.dumps(dict(rows=rows,reviews=reviews,modules=len(modules),reduction=reduction)))
shutil.rmtree(transport.SCRATCH)
