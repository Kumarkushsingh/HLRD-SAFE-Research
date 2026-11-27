"""Run the two archived builders with a shared linear recorder and HiGHS."""
import itertools
import json
import math
import sys
import warnings
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter
from statistics import median
from types import ModuleType, SimpleNamespace

import numpy as np
from scipy import __version__ as scipy_version
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

@dataclass(eq=False)
class Affine:
    terms: dict
    constant: float = 0
    def __add__(self, other):
        rhs = as_affine(other)
        terms = self.terms.copy()
        for i, coeff in rhs.terms.items():
            terms[i] = terms.get(i, 0) + coeff
        return Affine(terms, self.constant + rhs.constant)
    __radd__ = __add__
    def __mul__(self, scale):
        return Affine({i: c * scale for i, c in self.terms.items()}, self.constant * scale)
    __rmul__ = __mul__
    def __sub__(self, other):
        return self + as_affine(other) * -1
    def __eq__(self, other):
        return '=', self - other
    def __le__(self, other):
        return '<', self - other
    def __ge__(self, other):
        return '>', self - other


def as_affine(x):
    return x if isinstance(x, Affine) else Affine({}, float(x))


def quicksum(items: Iterable):
    terms = {}
    const = 0.0
    for item in items:
        term = as_affine(item)
        for i, c in term.terms.items():
            terms[i] = terms.get(i, 0) + c
        const += term.constant
    return Affine(terms, const)


@dataclass
class Recorder:
    name: str
    variables: list = field(default_factory=list)
    names: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    Params: SimpleNamespace = field(default_factory=SimpleNamespace)
    constant: float = 0.0
    def addVars(self, *axes, vtype, name, lb=0.0, ub=None):
        if ub is None:
            ub = 1.0 if vtype == 'B' else math.inf
        keys = axes[0] if len(axes) == 1 else itertools.product(*axes)
        entries = {}
        for key in keys:
            if key in entries:
                raise ValueError(f'duplicate {name}[{key!r}]')
            entries[key] = Affine({len(self.variables): 1})
            self.names.append((name, key))
            self.variables.append(dict(lb=lb, ub=ub, obj=0.0, type=vtype))
        return entries
    def addConstr(self, constraint, name):
        sense, affine = constraint
        if sense == '>':
            sense, affine = '<', affine * -1
        self.rows.append(dict(sense=sense, rhs=-affine.constant,
                              terms=sorted((i,c) for i,c in affine.terms.items() if c)))
        return name
    def setObjective(self, objective, sense):
        assert sense == 1
        self.constant = objective.constant
        for i,c in objective.terms.items():
            self.variables[i]['obj'] = c
    def setParam(self, name, value):
        setattr(self.Params, name, value)
    def update(self):
        pass


def construct(source, context, settings):
    module = ModuleType('gurobipy')
    module.Model = Recorder
    module.quicksum = quicksum
    module.GRB = SimpleNamespace(BINARY='B', CONTINUOUS='C', INTEGER='I', MINIMIZE=1)
    old = sys.modules.get('gurobipy')
    sys.modules['gurobipy'] = module
    try:
        namespace = {}
        exec(compile(source,'<archived HLRD builder>','exec'),namespace)
        builder = namespace['build_compact_hlrd_model']
        start = perf_counter()
        model, _, _ = builder(context, settings)
        return model, perf_counter() - start
    finally:
        if old is None:
            del sys.modules['gurobipy']
        else:
            sys.modules['gurobipy'] = old


def row_key(row, reorder=None):
    terms = tuple(sorted((reorder[i] if reorder is not None else i, c) for i,c in row['terms'] if c))
    rhs = row['rhs']
    sense = row['sense']
    if sense == '>':
        sense, terms, rhs = '<', tuple((i,-c) for i,c in terms), -rhs
    if sense == '=' and terms and terms[0][1] < 0:
        terms = tuple((i,-c) for i,c in terms)
        rhs = -rhs
    return sense, rhs, terms


def same_variables(a, b):
    fields=('lb','ub','obj','type')
    def key(v):
        return tuple(math.inf if k=='ub' and v[k]>=1e90 else v[k] for k in fields)
    return len(a)==len(b) and all(key(x)==key(y) for x,y in zip(a,b))


def solve(model, settings, primal_check):
    ii,jj,vv=[],[],[]
    lower,upper=[],[]
    for i,row in enumerate(model.rows):
        for j,a in row['terms']:
            ii.append(i); jj.append(j); vv.append(a)
        lower.append(row['rhs'] if row['sense']=='=' else -math.inf)
        upper.append(row['rhs'])
    matrix=coo_matrix((vv,(ii,jj)),shape=(len(lower),len(model.variables))).tocsc()
    c=np.array([v['obj'] for v in model.variables])
    bounds=Bounds([v['lb'] for v in model.variables],[v['ub'] for v in model.variables])
    integrality=np.array([int(v['type']!='C') for v in model.variables])
    start=perf_counter()
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore',message='Unrecognized options detected')
        res=milp(c,integrality=integrality,bounds=bounds,constraints=LinearConstraint(matrix,lower,upper),
                 options={'time_limit':settings['TimeLimit'],'mip_rel_gap':settings['MIPGap'],
                          'threads':settings['Threads'],'disp':False})
    elapsed=perf_counter()-start
    out=dict(solve_wall_s=elapsed, status=int(res.status), message=res.message)
    if res.x is not None:
        obj=float(res.fun)+model.constant
        out.update(incumbent=obj,best_bound=float(res.mip_dual_bound)+model.constant,
                   achieved_gap=float(res.mip_gap),
                   primal_validation=primal_check(dict(variables=model.variables,rows=model.rows,constant=model.constant),
                                                  dict(values=res.x.tolist(),attributes={'ObjVal':obj})))
    return out


def main():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('case_dir',type=Path)
    p.add_argument('--limit',type=float,default=120)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--repetitions',type=int,default=5)
    args=p.parse_args()
    from hlrd_safe.coding.verified_hlrd_compiler import compile_verified_hlrd_solver
    def load(pattern):
        p,=args.case_dir.glob(pattern)
        return json.loads(p.read_text())
    def primal_check(model,native,tol=1e-5):
        # Model and native-primal checks shared by both paths.
        x=native['values']
        assert all(math.isfinite(v) for v in x) and len(x)==len(model['variables'])
        for y,v in zip(x,model['variables']):
            assert v['lb']-tol<=y<=v['ub']+tol and (v['type']=='C' or abs(round(y)-y)<=tol)
        residual=0.0
        for row in model['rows']:
            delta=math.fsum(x[i]*a for i,a in row['terms'])-row['rhs']
            residual=max(residual,abs(delta) if row['sense']=='=' else delta)
        assert residual<=tol
        objective=model['constant']+math.fsum(y*v['obj'] for y,v in zip(x,model['variables']))
        assert abs(objective-native['attributes']['ObjVal'])<=tol
        return dict(status='PASS',max_row_violation=residual,tolerance=tol)
    case=args.case_dir.name
    from hlrd_safe.security.sandbox_worker import _decode_json_transport
    context=_decode_json_transport(load("native_solver_context.json"))
    cfg=load('*--source_input--solver_config.json')
    cfg['TimeLimit']=args.limit
    source_path,=args.case_dir.glob('*--source_input--generated_solver.py')
    generated_source=source_path.read_text()
    import re
    form_hash=re.search(r'FORMULATION_SHA256 = "([a-f0-9]{64})"',generated_source)[1]
    deterministic=compile_verified_hlrd_solver(frozen_formulation_sha256=form_hash).generated_solver_py
    generated,g_time=construct(generated_source,context,cfg)
    fixed,d_time=construct(deterministic,context,cfg)
    model=load('*--validated_model.json')
    assert same_variables(model['variables'],generated.variables)
    assert Counter(map(row_key,model['rows']))==Counter(map(row_key,generated.rows))
    order={name:i for i,name in enumerate(generated.names)}
    index=[order[k] for k in fixed.names]
    aligned=[v for _,v in sorted(zip(index,fixed.variables))]
    assert same_variables(generated.variables,aligned)
    gen_rows=Counter(map(row_key,generated.rows))
    det_rows=Counter(row_key(r,index) for r in fixed.rows)
    tautology=('<',0,())
    extra=gen_rows-det_rows
    assert set(extra)<={tautology} and not det_rows-gen_rows
    sources={'deterministic': deterministic, 'archived_generated': generated_source}
    trials={name: [] for name in sources}
    for repetition in range(args.repetitions+1):
        order=tuple(sources) if repetition%2 else tuple(reversed(sources))
        for name in order:
            builder_result, build_time=construct(sources[name],context,cfg)
            result=solve(builder_result,cfg,primal_check)
            if repetition:
                trials[name].append(dict(build_wall_s=build_time,**result))
    summary={}
    for name,rr in trials.items():
        summary[name]={f'median_{k}':median(r[k] for r in rr)
                       for k in ('build_wall_s','solve_wall_s','incumbent','best_bound','achieved_gap')}
        summary[name]['validated_trials']=sum(r['primal_validation']['status']=='PASS' for r in rr)
        summary[name]['incumbent_range']=[min(r['incumbent'] for r in rr),max(r['incumbent'] for r in rr)]
        summary[name]['maximum_row_violation']=max(r['primal_validation']['max_row_violation'] for r in rr)
    out=dict(case=case,backend='SciPy milp / HiGHS',scipy=scipy_version,parameters=cfg,
             archived_model_reconstruction='PASS',coefficient_and_nontrivial_row_multiset_equivalence='PASS',
             generated_extra_tautological_rows=sum(extra.values()),deterministic_rows=len(fixed.rows),
             variables=len(generated.variables),generated_rows=len(generated.rows),
             repetitions=args.repetitions,warm_up_per_path=1,summary=summary,trials=trials)
    args.output.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))

if __name__=='__main__':
    main()
