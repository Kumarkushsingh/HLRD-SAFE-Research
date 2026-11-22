import argparse
import json
import platform
import sys
from .. import __version__
from ..registry import load_results, policies
from ..evidence import repository_root,verify_evidence,materialize
from ..reproduction import reproduce
from ..replay import replay_published

def build_parser():
    parser=argparse.ArgumentParser(prog='hlrd-safe',description='Offline scientific reproduction; never starts a live experiment.')
    parser.add_argument('--version',action='version',version=__version__)
    sub=parser.add_subparsers(dest='command',required=True)
    doctor=sub.add_parser('doctor');doctor.add_argument('--repository')
    show=sub.add_parser('show-results');show.add_argument('--system',choices=['M0','M1','M2'],required=True);show.add_argument('--view',choices=['original','reconciled']);show.add_argument('--cases',action='store_true')
    rep=sub.add_parser('reproduce-results');rep.add_argument('--output',default='reproduced-results')
    replay=sub.add_parser('replay-evidence',help='Verify saved bytes and outcome coverage; no generated code is executed.');replay.add_argument('--suite',choices=['published'],default='published');replay.add_argument('--repository')
    verify=sub.add_parser('verify-evidence',help='Verify archived byte hashes without native-model replay.');verify.add_argument('--repository')
    mat=sub.add_parser('materialize-historical');mat.add_argument('--group',required=True);mat.add_argument('--output',required=True);mat.add_argument('--repository')
    sub.add_parser('show-policies')
    return parser

def main(argv=None):
    args=build_parser().parse_args(argv)
    try:
        if args.command=='doctor':
            for system in ('M0','M1','M2'):load_results(system)
            load_results('M1','original')
            try:root=str(repository_root(args.repository));asset=(repository_root(args.repository)/'artifacts/published-evidence.zip').is_file()
            except ValueError:root=None;asset=False
            result=dict(status='PASS',scope='offline_result_package',python=platform.python_version(),platform=platform.platform(),repository=root,evidence_asset_present=asset,live_solver_qualification='NOT_PERFORMED',historical_engines_imported=False)
        elif args.command=='show-results':
            if args.system!='M1' and args.view:raise ValueError('--view applies only to M1')
            rows=load_results(args.system,args.view)
            result=dict(system=args.system,view=args.view or ('reconciled' if args.system=='M1' else 'original'),cases=len(rows),validated_feasible=sum(r.get('validated_feasible') is True for r in rows),comparison_note='M2 has additional code-acceptance gates; differences cannot be attributed exclusively to HITL.')
            if args.cases:result['records']=rows
        elif args.command=='reproduce-results':result=reproduce(args.output)
        elif args.command=='replay-evidence':
            for system in ('M0','M1','M2'):load_results(system)
            load_results('M1','original')
            result=replay_published(repository_root(args.repository))
        elif args.command=='verify-evidence':result=verify_evidence(repository_root(args.repository))
        elif args.command=='materialize-historical':result=materialize(repository_root(args.repository),args.group,args.output)
        else:result=policies()
        print(json.dumps(result,indent=2,ensure_ascii=False));return 0
    except (ValueError,OSError,KeyError) as exc:
        print(json.dumps(dict(status='BLOCKED',error=str(exc)),ensure_ascii=False),file=sys.stderr);return 2
