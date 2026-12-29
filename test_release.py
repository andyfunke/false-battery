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
                      run='fresh', modules=16, reviews=json.loads(Path('sample.json').read_bytes()),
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

    def test_each_scope_needs_its_own_writer_for_every_case(self):
        for scope, writer, other in (
                ('ROOT', 'megistus.root_integration_testgen', 'megistus.testgen'),
                ('card:a', 'megistus.testgen', 'megistus.root_integration_testgen')):
            p = dict(inventory=dict(scope=scope,cases={'x':1,'y':1}), tests={'x':['a'],'y':['b']},
                     writers={'a':writer,'b':writer}, parallax=dict(ascend=True,scope=['t','r']))
            release.check_scope(scope,p,'t','r')
            for change in (lambda p:p['writers'].update(b=other),
                           lambda p:p['tests'].update(y=[]) or p['writers'].pop('b'),
                           lambda p:p['tests'].update(y=['a']),
                           lambda p:p['parallax'].update(ascend=False),
                           lambda p:p['parallax'].update(scope=['t','s']),
                           lambda p:p.pop('parallax'),
                           lambda p:p.update(panoptic=p['parallax'])):
                bad = copy.deepcopy(p)
                change(bad)
                with self.assertRaises(ValueError):
                    release.check_scope(scope,bad,'t','r')

    def test_saved_receipt_with_the_earlier_field_name_still_validates(self):
        p = dict(inventory=dict(scope='ROOT',cases={'x':1}), tests={'x':['a']},
                 writers={'a':'megistus.root_integration_testgen'}, panoptic=dict(ascend=True,scope=['t','r']))
        release.check_scope('ROOT',p,'t','r')
        for change in (lambda p:p['panoptic'].update(ascend=False),
                       lambda p:p['panoptic'].update(scope=['t','s'])):
            bad = copy.deepcopy(p)
            change(bad)
            with self.assertRaises(ValueError):
                release.check_scope('ROOT',bad,'t','r')
