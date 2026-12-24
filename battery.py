"""One command for the pinned, finite falsification battery (Python 3.11+, POSIX)."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import uuid

from judge import decide, reconcile

ROOT = Path(__file__).resolve().parent
SNAP = ROOT / 'snapshot'

def check_sources(files):
    actual = {str(p.relative_to(SNAP)) for p in SNAP.rglob('*') if p.is_file()}
    if actual != set(files):
        raise ValueError('snapshot membership mismatch')
    for path, (_, _, _, expected) in files.items():
        if sha256((SNAP/path).read_bytes()).hexdigest() != expected:
            raise ValueError('changed source '+path)

def prepare(files):
    if SNAP.exists():
        check_sources(files)
        return
    grouped = defaultdict(list)
    for dest, (repo, commit, source, expected) in files.items():
        grouped[repo].append((dest, commit, source, expected))
    with tempfile.TemporaryDirectory(dir=ROOT) as work:
        def fetch(repo):
            folder = Path(work)/repo
            subprocess.run(['git','clone','-q','--no-checkout',
                            f'https://github.com/andyfunke/{repo}.git',str(folder)],
                           check=True,timeout=180)
            for dest, commit, source, expected in grouped[repo]:
                data = subprocess.check_output(['git','show',commit+':'+source],cwd=folder,timeout=30)
                if sha256(data).hexdigest()!=expected:
                    raise ValueError('wrong content '+dest)
                path=Path(work)/'bundle'/dest
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(data)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(fetch,grouped))
        (Path(work)/'bundle').rename(SNAP)
    check_sources(files)

def execute(args, log, seconds):
    proc=subprocess.Popen([sys.executable,'-B',*args],stdout=log,stderr=log,start_new_session=True)
    try:
        return proc.wait(timeout=seconds)
    except BaseException:
        os.killpg(proc.pid,signal.SIGKILL)
        proc.wait()
        raise

def verify_frozen():
    for line in Path('frozen.sha256').read_text().splitlines():
        expected,name=line.split()
        if sha256(Path(name).read_bytes()).hexdigest()!=expected:
            raise ValueError('frozen input changed '+name)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true',help='use the verified local snapshot only')
    opts=parser.parse_args()
    os.chdir(ROOT)
    report={'run':uuid.uuid4().hex,'verdict':'HOLD'}
    def publish():
        temp=Path('.'+report['run']+'.json')
        temp.write_text(json.dumps(report,indent=2)+'\n')
        temp.replace('report.json')
    publish()
    try:
        verify_frozen()
        inv=json.loads(Path('inventory.json').read_text())
        files=json.loads(Path('sources.json').read_text())
        report.update(pins=inv['pins'],manifest=sha256(Path('frozen.sha256').read_bytes()).hexdigest())
        if opts.offline:
            check_sources(files)
        else:
            prepare(files)
        with tempfile.TemporaryDirectory() as temp, open('run.log','w') as log:
            if execute(['-m','unittest','-v','test_contract'],log,30):
                raise ValueError('oracle self-check failed')
            path=Path(temp)/'results.json'
            code=execute(['worker.py',str(path)],log,300)
            if path.exists():
                report.update(json.loads(path.read_bytes()))
        verify_frozen()
        check_sources(files)
        rows=report.get('rows',[])
        verdict=decide(inv['required'],rows)
        mapped=inv['falsifiers']
        if set(mapped)!={f'F{i:02}' for i in range(1,16)}:
            raise ValueError('incomplete mapping')
        report['falsifiers']={f:decide(keys,[r for r in rows if r[0] in keys])
                              for f,keys in mapped.items()}
        if verdict!='FAIL' and (code or not reconcile(report.get('reviews',[])) or
                                set(report['falsifiers'].values())!={'PASS'}):
            verdict='HOLD'
        report['verdict']=verdict
    except Exception as exc:
        report['error']=str(exc)
        print(exc,file=sys.stderr)
    publish()
    print(report['verdict'],len(report.get('rows',[])),'records. See report.json and run.log')
    return {'PASS':0,'FAIL':1,'HOLD':2}[report['verdict']]

if __name__=='__main__':
    sys.exit(main())
