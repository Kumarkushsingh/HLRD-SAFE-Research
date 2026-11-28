"""Install separated review and qualification tools into an existing r5 folder."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import uuid

FILES = {
    'REVIEWER_5.42.96.md': ('578c7ff2a5b2bc17b3f7e065352644fc31d3c175', '68ad840271c08aa3bf657713f61a99e52586b0b5'),
    'reviewer96/launcher.py': ('644fe4de6cf5db6dee242a849eaaf4edab93f839',),
    'reviewer96/questionnaire.py': ('de97eb5d84a542bae5339edd95588ce75eea9392',),
    'reviewer96/compatibility.py': (),
    'reviewer96/qualification_export.py': (),
    'docs/REVIEWER_EXECUTION_QUALIFICATION.md': (),
    'reproducibility/qualification/r5_grounding_compatibility.json': (),
    'reproducibility/qualification/reported_local_runs.json': (),
}



def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def install(source, target):
    source=Path(source).resolve();target=Path(target).expanduser().resolve()
    if not (target/'reviewer.py').is_file() or not (target/'reviewer96/questionnaire.py').is_file():
        raise ValueError('Target must be the existing r5 release folder containing reviewer.py')
    if source==target:
        return {'status':'ALREADY_IN_SOURCE','directory':str(target),
                'next':'Use review, then decide, then resume; export-qualification preserves local evidence.'}
    rows=[]
    for rel,old in FILES.items():
        src=source/rel;dst=target/rel
        if not src.is_file() or src.is_symlink() or dst.is_symlink():
            raise ValueError('Missing or linked interface file: '+rel)
        data=src.read_bytes()
        if dst.exists() and blob(dst.read_bytes()) not in {*old,blob(data)}:
            raise ValueError('Unexpected local changes; nothing installed: '+rel)
        if not dst.exists() and old:
            raise ValueError('Existing launcher missing; nothing installed')
        rows.append((rel,dst,data))
    backup=target/'outputs/reviewer96/interface_updates'/('qualification_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8])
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
    receipt={'status':'INSTALLED','revision':'qualification_tools_r6','directory':str(target),
             'backup':str(backup),'historical_results_modified':False,'previous_engines_modified':False,
             'provider_calls':0,'next':'Run python3.12 reviewer.py export-qualification. No setup rerun is needed.'}
    (backup/'INSTALL_RECORD.json').write_text(json.dumps(receipt,indent=2))
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--target',type=Path,required=True)
    a=p.parse_args();print(json.dumps(install(Path(__file__).parent,a.target),indent=2))


if __name__=='__main__':main()
