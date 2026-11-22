#!/usr/bin/env python3
"""Local offline qualification: no provider calls and no solver runs."""
import sys
sys.dont_write_bytecode=True
import argparse
import hashlib
import json
from pathlib import Path
import socket
import unittest
BASE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(__doc__);p.add_argument('--repo',type=Path,default=Path.home()/'Documents/HLRD-SAFE-5.42.95-sum-domain-corrective-release');args=p.parse_args()
repo=args.repo.resolve();sys.path[:0]=[str(BASE),str(repo/'src'),str(repo)]
from paired_ablation.core import snapshot_paths,launcher_snapshot,write,compare_source_inventory
expected=json.loads((BASE/'expected_engine_source.json').read_text());actual=snapshot_paths(repo)
inventory_check=compare_source_inventory(expected,actual)
if inventory_check['status']!='PASS':
    print(json.dumps({'error':'Engine differs from the uploaded 5.42.95 source',**inventory_check},indent=2));sys.exit(2)
# These source bytes were absent from the export, so check syntax locally and
# freeze their hashes in engine_source. This is not a historical byte match.
import ast
for relative in inventory_check['locally_enrolled_export_omissions']:
    ast.parse((repo/relative).read_text(),filename=relative)
def blocked_network(*a,**k):raise RuntimeError('Network prohibited during offline qualification')
socket.socket.connect=blocked_network
suite=unittest.defaultTestLoader.discover(str(BASE/'tests'))
result=unittest.TextTestRunner(verbosity=1).run(suite)
report={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'source_inventory_check':inventory_check,'engine_source':actual,'launcher_source':launcher_snapshot(),'live_api_calls':0,'solver_runs':0,'qualification_scope':'offline runner and native Stage1 adapter; does not certify provider delivery or scientific outcomes'}
write(BASE/'qualification.json',report)
print(json.dumps({k:v for k,v in report.items() if k not in ('engine_source','launcher_source')},indent=2))
sys.exit(0 if result.wasSuccessful() else 1)
