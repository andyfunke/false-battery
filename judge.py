"""Independent oracle for the three frozen transport fixtures."""
import json
from collections import Counter
from hashlib import sha256

def decide(expected, rows):
    if any(v=='FAIL' for _,v in rows):
        return 'FAIL'
    if not expected or len(set(expected))!=len(expected):
        return 'HOLD'
    if Counter(expected)!=Counter(k for k,_ in rows):
        return 'HOLD'
    return 'PASS' if all(v=='PASS' for _,v in rows) else 'HOLD'

def eligible(watches, current):
    # None denotes absence. A present value must carry a version.
    return all((k not in current if v is None else current.get(k)==v)
               for k,v in watches.items())

def digest(record):
    return sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()

def reconcile(rows):
    try:
        if len(rows)!=3 or len({r['ticket'] for r in rows})!=3:
            return False
        outcomes=set()
        for r in rows:
            if (r['actor'],r['operator'],r['phase'])!=('lovelace','ada.checkpoint','review'):
                return False
            s,a=r['source'],r['advice']
            e=s['evidence']
            if not r['ticket'] or r['ticket']!=s['ticket'] or s['ticket']!=e['ticket']:
                return False
            if r['revision']!=s['revision'] or s['revision']!='v1':
                return False
            if a['reference']!={'address':'parallax','sha256':digest(s)}:
                return False
            if e['root']!='root' or e['history']!=[[True,True,True]]*2:
                return False
            p=e['plan']['root']
            if p['selected']!='big' or p['alternatives']!=['big','small'] or p['children']:
                return False
            if p['recipient']!='reader' or p['model'] is not True or p['floor']!=800 or p['probability']!=[900,900]:
                return False
            if p['tolerance']!=0 or p['bounds']['small']!=[70,70] or p['bounds']['big'] not in ([40,40],[70,70]):
                return False
            if e['receipts']!=[dict(node='root',revision='v1',recipient='reader',action='big',
                                    children=[],hit=True,join=True,verified=True,locator='read/1')]:
                return False
            if e['revision']=='old':
                verdict,flow='HOLD','OBSERVE'
                if s['result']['trace'] or s['result']['reason']!='stale evidence':
                    return False
            elif e['revision']=='v1':
                # Independent point-utility oracle for this fixture.
                verdict='FAIL' if 70-p['bounds']['big'][0]>0 else 'PASS'
                flow='FLOW'
                root=s['result']['trace']['root']
                if root!=dict(receipt='PASS',hit='PASS',join='PASS',model='PASS',
                              reliability='PASS',regret=verdict,children={},verdict=verdict):
                    return False
            else:
                return False
            if any((x['verdict'],x['trajectory'])!=(verdict,flow) for x in (a,s['result'])):
                return False
            outcomes.add(verdict)
        return outcomes=={'FAIL','PASS','HOLD'}
    except (KeyError,TypeError,ValueError,IndexError):
        return False
