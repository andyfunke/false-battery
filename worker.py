import sys, os, unittest, json, tempfile, hashlib, shutil
from pathlib import Path
from itertools import product
from copy import deepcopy
from judge import reconcile, digest, eligible

out=Path(sys.argv[1])
base=Path(__file__).resolve().parent/'snapshot'
patrons=base/'package/references/patrons'
sys.path[:0]=[str(base),str(base/'shipped'),str(base/'tests'),str(patrons/'lovelace/scripts'),str(patrons/'horus/scripts'),str(patrons/'archimedes/scripts')]
os.environ['CHIRON_PACKAGE']=str(base/'package')
sys.argv=['worker',str(base/'skills/chiron-constellation')]
import importlib.util
import test_loop, test_transport as transport, archimedes, parallax
from dispatch import verify

inventory=json.loads(Path('inventory.json').read_text())
# The Parallax code that ships with Horus, pinned by hash. The Lovelace copy above is a different revision.
_ship=base/'shipped/skills/horus/scripts/parallax.py'
assert hashlib.sha256(_ship.read_bytes()).hexdigest()==inventory['pins']['shipped_parallax_sha256']
_spec=importlib.util.spec_from_file_location('parallax_shipped',_ship)
shipped=importlib.util.module_from_spec(_spec); _spec.loader.exec_module(shipped)
reviews=[]
class Capture(tempfile.TemporaryDirectory):
    def __exit__(self,*args):
        session=Path(self.name)/'session'
        try:
            state=json.loads((session/'run.json').read_bytes())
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
            e=shipped.Epoch('e','v',{'a':(None,'A')})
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
            c=shipped.Circuit({'y':rule},{'a':False})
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
        for name in ('recipient','action','revision','verified','join','hit','locator'):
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
assert len(modules)==16
for name in ['horus','lovelace']:
    assert modules[name]['commit']==inventory['pins'][name]
assert Path(parallax.__file__).resolve()==patrons/'lovelace/scripts/parallax.py'
runner=unittest.TextTestRunner(resultclass=Results,verbosity=2)
for key in inventory['required']:
    transport.TemporaryDirectory=Capture if key.endswith('test_parallax_reaches_ada_and_delivery') else tempfile.TemporaryDirectory
    if key.startswith(('test_observation.','test_tunnel.')):
        # These modules say `from parallax import ...`; give them the shipped module, then put the Lovelace one back.
        kept=sys.modules.get('parallax'); sys.modules['parallax']=shipped
    test=challenge(key.split('.')[1]) if key.startswith('challenge.') else unittest.defaultTestLoader.loadTestsFromName(key)
    result=runner.run(test)
    if key.startswith(('test_observation.','test_tunnel.')):
        sys.modules['parallax']=kept
    if result.failures: rows.append([key,'FAIL'])
    elif result.errors or result.skipped: rows.append([key,'HOLD'])
    out.write_text(json.dumps(dict(rows=rows,reviews=reviews,modules=len(modules),reduction=reduction)))
shutil.rmtree(transport.SCRATCH)
