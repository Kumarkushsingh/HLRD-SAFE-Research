"""Install focused report and evidence-retention refinements into r6/r7/r8 without reruns."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import uuid

FILES = {
    'reviewer96/launcher.py': ('5a18380920609809a25de051419b2244490e1c34', 'f3f6905fd8367845e7f94df0508a89eb62d215fd'),
    'reviewer96/final_report.py': ('532fa33b1cc9c8d66dbb55b776b2c2ee7205ed28', '38f5b71ad24eed5094d5a24919fb934d3aa71ba7'),
    'reviewer96/qualification_export.py': ('42264731c35dc81bcab695510e32213affa734ec', '53c691c91e88adb4e0c5960ec6c7b09c2fea7326'),
    'docs/FINAL_RUN_REPORT.md': ('3c8c6c3500d472864a16dcfd0d6065bcb312a512', '7165bd7c09621d04c062d2542e66835a959e1e18'),
}



def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def install(source, target):
    source=Path(source).resolve();target=Path(target).expanduser().resolve()
    if not (target/'reviewer.py').is_file() or not (target/'reviewer96/qualification_export.py').is_file():
        raise ValueError('Target must be the existing r6, r7 or r8 release folder containing reviewer.py')
    if source==target:
        return {'status':'ALREADY_IN_SOURCE','directory':str(target),
                'next':'Use reviewer.py report --run-dir RUN_DIRECTORY --open.'}
    rows=[]
    for rel,old in FILES.items():
        src=source/rel;dst=target/rel
        if not src.is_file() or src.is_symlink() or dst.is_symlink():
            raise ValueError('Missing or linked interface file: '+rel)
        data=src.read_bytes()
        if dst.exists() and blob(dst.read_bytes()) not in {*old,blob(data)}:
            raise ValueError('Unexpected local changes; nothing installed: '+rel)
        if not dst.exists() and rel in ('reviewer96/launcher.py', 'reviewer96/qualification_export.py'):
            raise ValueError('Existing launcher missing; nothing installed')
        rows.append((rel,dst,data))
    backup=target/'outputs/reviewer96/interface_updates'/('report_refinements_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8])
    backup.mkdir(parents=True)
    for rel,dst,data in rows:
        if dst.exists():
            p=backup/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(dst,p)
    completed=[]
    try:
        for rel,dst,data in rows:
            dst.parent.mkdir(parents=True,exist_ok=True)
            temp=dst.with_name(dst.name+'.'+uuid.uuid4().hex+'.tmp')
            try:
                with temp.open('xb') as f:f.write(data)
                os.replace(temp,dst);completed.append((rel,dst))
            finally:
                temp.unlink(missing_ok=True)
    except BaseException:
        for rel,dst in reversed(completed):
            prior=backup/rel
            if prior.exists():shutil.copyfile(prior,dst)
            else:dst.unlink(missing_ok=True)
        raise
    receipt={'status':'INSTALLED','revision':'final_run_report_r8_1','directory':str(target),
             'backup':str(backup),'historical_results_modified':False,'previous_engines_modified':False,'candidate_sources_regenerated':False,
             'provider_calls':0,'solver_runs':0,'next':'Run python3.12 reviewer.py report --run-dir RUN_DIRECTORY --open. No setup rerun is needed.'}
    (backup/'INSTALL_RECORD.json').write_text(json.dumps(receipt,indent=2))
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--target',type=Path,required=True)
    a=p.parse_args();print(json.dumps(install(Path(__file__).parent,a.target),indent=2))


if __name__=='__main__':main()
