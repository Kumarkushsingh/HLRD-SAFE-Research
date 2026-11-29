import copy
import unittest
from hlrd_safe.replay import primal_check
from hlrd_safe.cli import build_parser

class NativeReplayTests(unittest.TestCase):
    def test_cli_commands(self):
        parser=build_parser();sub=next(a for a in parser._actions if a.dest=='command')
        self.assertTrue({'doctor','show-results','verify-evidence','replay-evidence','reproduce-results','materialize-historical','show-policies'}<=set(sub.choices))
    def test_capacity_bound_integer_and_objective_mutations(self):
        m=dict(variables=[dict(lb=0,ub=2,type='I',obj=3)],constant=0,rows=[dict(terms=[[0,1]],rhs=1,sense='<')])
        n=dict(values=[1],attributes=dict(ObjVal=3));primal_check(m,n)
        variants=[]
        bad=copy.deepcopy(n);bad['values']=[1.5];variants.append(bad)
        bad=copy.deepcopy(n);bad['values']=[3];variants.append(bad)
        bad=copy.deepcopy(n);bad['attributes']['ObjVal']=4;variants.append(bad)
        bad=copy.deepcopy(n);bad['values']=[float('nan')];variants.append(bad)
        for v in variants:
            with self.assertRaises(ValueError):primal_check(m,v)
        bad=copy.deepcopy(m);bad['rows'][0]['rhs']=0
        with self.assertRaisesRegex(ValueError,'ROW_VIOLATION'):primal_check(bad,n)
