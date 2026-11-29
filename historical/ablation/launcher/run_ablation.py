#!/usr/bin/env python3
"""Five-branch paired formulation study. Writes only to the study directory."""
import sys
sys.dont_write_bytecode=True
import argparse
import fcntl
import getpass
import json
import os
from pathlib import Path
from paired_ablation.core import Study, Blocked, read, prepare

BASE=Path(__file__).resolve().parent

def main(argv=None):
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('action',choices=['prepare','status','generate','automatic','extra','review','decide','resume','adjudicate','assessment-pack','retry-delivery','export'])
    p.add_argument('--repo',type=Path,default=Path.home()/'Documents/HLRD-SAFE-5.42.95-sum-domain-corrective-release')
    p.add_argument('--study',type=Path,default=BASE/'study')
    p.add_argument('--delivery',type=Path);p.add_argument('--reason',default='');p.add_argument('--candidate');p.add_argument('--decision-file',type=Path)
    p.add_argument('--token-ceiling',type=int);p.add_argument('--max-output-tokens',type=int,default=32768)
    p.add_argument('--live',action='store_true',help='Permit provider calls for the selected action; no solver runs are possible.')
    a=p.parse_args(argv);root=a.study.resolve()
    repo_argument=a.repo.resolve()
    if root==repo_argument or repo_argument in root.parents:raise Blocked('Study directory must be outside the frozen M2 repository.')
    root.parent.mkdir(parents=True,exist_ok=True)
    lock=(root.parent/('.'+root.name+'.lock')).open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise Blocked('Another study launcher is running.')
    if a.action=='prepare':
        if a.token_ceiling is None:raise Blocked('Set --token-ceiling explicitly before preparation.')
        from paired_ablation.core import snapshot_paths,launcher_snapshot
        qualification=read(BASE/'qualification.json') if (BASE/'qualification.json').exists() else {}
        if qualification.get('status')!='PASS' or qualification.get('engine_source')!=snapshot_paths(repo_argument) or qualification.get('launcher_source')!=launcher_snapshot():raise Blocked('Run python3 QUALIFY.py --repo PATH successfully before preparation.')
        return prepare(a.repo,root,read(BASE/'design.json'),a.token_ceiling,a.max_output_tokens)
    study=Study(root)
    if a.action=='status':return study.status()
    if a.action=='export':return study.export()
    if a.action=='assessment-pack':return study.assessment_pack()
    if a.action=='adjudicate':
        if not a.decision_file:raise Blocked('--decision-file is required.')
        return study.adjudicate(read(a.decision_file))
    study.validate_sources()
    if a.action=='retry-delivery':
        if not a.delivery:raise Blocked('--delivery required.')
        return study.retry_delivery(a.delivery,a.reason)
    repo=Path(study.manifest['repo'])
    sys.path[:0]=[str(repo/'src'),str(repo)]
    from paired_ablation.engine import NativeEngine
    study.engine=NativeEngine(study.manifest)
    if a.action in ('generate','automatic','extra','resume'):
        if not a.live:raise Blocked('Use --live to permit provider calls. Preparation and review never start scientific calls.')
        if not os.environ.get('OPENAI_API_KEY'):os.environ['OPENAI_API_KEY']=getpass.getpass('Provider API key (hidden): ')
        study.engine.delegate.api_key=os.environ['OPENAI_API_KEY']
    if a.action=='generate':return study.generate()
    if a.action=='automatic':return study.automatic()
    if a.action=='extra':return study.extra()
    if a.action=='review':
        if not a.candidate:raise Blocked('--candidate required.')
        return study.review(a.candidate)
    if a.action=='decide':
        if not a.candidate or not a.decision_file:raise Blocked('--candidate and --decision-file required.')
        return study.decision(a.candidate,read(a.decision_file))
    if a.action=='resume':
        study.generate();study.automatic();study.extra()
        for cid in study.design['initial_generation_schedule']:
            result=study.human(cid)
            if result['status']=='AWAITING_HUMAN_REVIEW':return result
        study.export();return study.status()

if __name__=='__main__':
    try:print(json.dumps(main(),indent=2,ensure_ascii=False))
    except (Blocked,ValueError,FileNotFoundError,ImportError) as e:
        print(json.dumps({'status':'BLOCKED','error':str(e),'evidence_preserved':True}),file=sys.stderr);sys.exit(2)
