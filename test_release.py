import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import judge
import release


class Release(unittest.TestCase):
    def test_exact_evidence(self):
        inventory = json.loads(Path('inventory.json').read_bytes())
        report = dict(manifest=release.MANIFEST, pins=inventory['pins'], verdict='PASS',
                      run='fresh', modules=12, reviews=json.loads(Path('sample.json').read_bytes()),
                      rows=[[k,'PASS'] for k in inventory['required']],
                      falsifiers={k:'PASS' for k in inventory['falsifiers']})
        release.validate(report, inventory, judge.reconcile)
        for change in (lambda r:r.update(verdict='HOLD'),lambda r:r.update(verdict='FAIL'),
                       lambda r:r['rows'].pop(),lambda r:r['rows'].append(r['rows'][0]),
                       lambda r:r['falsifiers'].pop('F09'),lambda r:r['reviews'].reverse() or r['reviews'].pop(),
                       lambda r:r.update(manifest='stale')):
            bad = copy.deepcopy(report)
            change(bad)
            with self.assertRaises(ValueError):
                release.validate(bad, inventory, judge.reconcile)

    def test_no_stale_file(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict('os.environ',FALSE_BATTERY_HOME=temp):
            Path(temp,'report.json').write_text('{"verdict":"PASS"}')
            with self.assertRaises(OSError):
                release.run()

    def test_root_needs_both_writers(self):
        p = dict(inventory=dict(scope='ROOT',cases={'x':1}), tests={'x':['a','b']},
                 writers={'a':'megistus.testgen','b':'megistus.root_integration_testgen'},
                 panoptic=dict(ascend=True,scope=['t','r']))
        release.check_scope('ROOT',p,'t','r')
        with self.assertRaises(ValueError):
            release.check_scope('ROOT',p,'t','s')
        p['writers']['b']='megistus.testgen'
        with self.assertRaises(ValueError):
            release.check_scope('ROOT',p,'t','r')
