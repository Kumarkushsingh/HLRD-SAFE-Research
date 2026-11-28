"""Install only the terminal-review wrapper into an existing 5.42.96 folder."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import uuid

FILES = {
    'reviewer96/launcher.py': '4f9b3a12fb1a6468243ce0a2b7c87cfc5b514b92',
    'reviewer96/continuation.py': 'a9fab6bd7b28f4002e70b51f4dd4bab66fb8ea41',
    'reviewer96/questionnaire.py': None,
}


def blob(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def install(source, target):
    source=Path(source).resolve();target=Path(target).expanduser().resolve()
    if source==target:
        return {'status':'ALREADY_IN_SOURCE','directory':str(target)}
    if not (target/'reviewer.py').is_file():
        raise ValueError('Target must contain reviewer.py')
    rows=[]
    for rel,old in FILES.items():
        src=source/rel;dst=target/rel
        if not src.is_file() or src.is_symlink() or dst.is_symlink():
            raise ValueError('Missing source file or linked path: '+rel)
        data=src.read_bytes()
        if dst.exists() and blob(dst.read_bytes()) not in {old,blob(data)}:
            raise ValueError('Unexpected local interface changes; nothing installed: '+rel)
        if not dst.exists() and old is not None:
            raise ValueError('Existing interface missing; nothing installed: '+rel)
        rows.append((rel,src,dst,data))
    backup=target/'outputs/reviewer96/interface_updates'/(dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8])
    backup.mkdir(parents=True)
    records=[]
    for rel,src,dst,data in rows:
        if dst.exists():
            p=backup/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(dst,p)
        records.append({'path':rel,'before':blob(dst.read_bytes()) if dst.exists() else None,'after':blob(data)})
    (backup/'INSTALL_RECORD.json').write_text(json.dumps(records,indent=2))
    completed=[]
    try:
        for rel,src,dst,data in rows:
            temp=dst.with_name(dst.name+'.install-'+uuid.uuid4().hex+'.tmp')
            try:
                with temp.open('xb') as f:f.write(data)
                os.replace(temp,dst)
                completed.append((rel,dst))
            finally:
                temp.unlink(missing_ok=True)
    except BaseException:
        for rel,dst in reversed(completed):
            prior=backup/rel
            if prior.exists():shutil.copyfile(prior,dst)
            else:dst.unlink(missing_ok=True)
        raise
    return {'status':'INSTALLED','directory':str(target),'backup':str(backup),
            'engine_or_run_files_modified':False,'provider_calls':0,
            'next':'python3.12 reviewer.py decide --open'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--target',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(install(Path(__file__).parent,a.target),indent=2))


if __name__=='__main__':
    main()
