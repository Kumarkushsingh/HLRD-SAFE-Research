"""Captured A(pi) alias regression; source recognition, not approval or solving."""
import copy
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l
from reviewer96.engine_overlay import apply, REVISION, M2_ARC_SCOPE_REVISION, M2_RENDER_REVISION, M2_REPAIR_REVISION

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/fixtures/reviewer96_arc_scope/captured_constraint.json'


class RunEngineBindingTests(unittest.TestCase):
    def test_existing_runs_keep_old_engine_and_context_is_restored(self):
        with tempfile.TemporaryDirectory() as t, patch.object(l, 'WORK', Path(t)):
            self.assertEqual(l.engine('M2').name, 'M2_' + M2_REPAIR_REVISION)
            for ident, expected in [({'system': 'M2'}, REVISION),
                                    ({'system': 'M2', 'engine_revision': M2_ARC_SCOPE_REVISION}, M2_ARC_SCOPE_REVISION),
                                    ({'system': 'M2', 'engine_revision': M2_RENDER_REVISION}, M2_RENDER_REVISION),
                                    ({'system': 'M2', 'engine_revision': M2_REPAIR_REVISION}, M2_REPAIR_REVISION)]:
                with l.bound_engine(ident):
                    self.assertEqual(l.engine('M2').name, 'M2_' + expected)
                    self.assertEqual(l.engine('M1').name, 'M1_' + REVISION)
                self.assertEqual(l.engine('M2').name, 'M2_' + M2_REPAIR_REVISION)
            with self.assertRaisesRegex(ValueError, 'Unknown run engine'):
                with l.bound_engine({'system': 'M2', 'engine_revision': '../../other'}):
                    self.fail('Unknown source cannot fall back')

    def test_resume_review_recovery_and_clarification_use_bound_engine(self):
        from reviewer96 import continuation, clarification
        ident = {'system': 'M2'}
        with patch.object(l, '_execute', side_effect=lambda *a: l.engine('M2').name):
            self.assertEqual(l.execute(Path('run'), ident), 'M2_' + REVISION)
        args = type('Args', (), {'run_dir': Path('run'), 'live': True})()
        with patch.object(l, 'checked_run', return_value=(Path('run'), ident)):
            for module, method, inner in [(l, 'review', '_review'),
                                          (continuation, 'recover', '_recover')]:
                with patch.object(module, inner, side_effect=lambda *a: l.engine('M2').name):
                    self.assertEqual(getattr(module, method)(args), 'M2_' + REVISION)
            with patch.object(clarification, '_preflight', side_effect=lambda *a: l.engine('M2').name):
                self.assertEqual(clarification.preflight(Path('run'), Path('response')), 'M2_' + REVISION)
        self.assertEqual(l.engine('M2').name, 'M2_' + M2_REPAIR_REVISION)


class ArcScopeAliasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (ROOT / 'artifacts/published-evidence.zip').is_file():
            raise unittest.SkipTest('Pinned evidence asset not installed')
        from hlrd_safe.evidence import catalog
        import zipfile
        cls.temp = tempfile.TemporaryDirectory()
        cls.engine = Path(cls.temp.name) / 'engine'
        c = catalog(ROOT)
        with zipfile.ZipFile(ROOT / 'artifacts/published-evidence.zip') as z:
            for row in c['groups']['M2_source']['files']:
                if (row['path'].startswith('src/') and row['path'].endswith('.py')
                        or row['path'] == 'scripts/run_three_configuration_case.py'):
                    raw = z.read('objects/' + row['sha256'])
                    assert hashlib.sha256(raw).hexdigest() == row['sha256']
                    p = cls.engine / row['path']; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw)
            row = next(r for r in c['groups']['M2_final']['files'] if r['path'] ==
                       'runs/rep1_m2_0001_mh1_standard_rep01/state/rep1_m2_0001_mh1_standard_rep01.json')
            raw = z.read('objects/' + row['sha256'])
            assert hashlib.sha256(raw).hexdigest() == row['sha256']
            cls.state_file = Path(cls.temp.name) / 'baseline_state.json'; cls.state_file.write_bytes(raw)
            retained = []
            for row in c['groups']['M2_final']['files']:
                if '/state/' not in row['path'] or not row['path'].endswith('.json'):
                    continue
                raw = z.read('objects/' + row['sha256'])
                assert hashlib.sha256(raw).hexdigest() == row['sha256']
                state = json.loads(raw)
                retained.append({'run_id': state['run_id'], 'formulation': state['formulation'],
                                 'formulation_package': {'public_symbolic_helpers': state['formulation_package']['public_symbolic_helpers']}})
            assert len(retained) == 54
            cls.retained_file = Path(cls.temp.name) / 'retained_formulations.json'
            cls.retained_file.write_text(json.dumps(retained))
        cls.before_source = (cls.engine / 'src/hlrd_safe/formulation/representation_normalizer.py').read_bytes()

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, 'temp'): cls.temp.cleanup()

    def replay(self, phase):
        # Captured constraint + a separate saved complete-formulation fixture.
        # No claim that the full user's state or actual transition was supplied.
        code = r'''
import copy,json,sys
from pathlib import Path
from hlrd_safe.formulation.representation_normalizer import normalize_public_contract_representation as normalize
from hlrd_safe.hitl.human_readable_formulation import build_human_readable_formulation as render
state=json.loads(Path(sys.argv[1]).read_text()); captured=json.loads(Path(sys.argv[2]).read_text())
f=state['formulation']; f['constraints']=[copy.deepcopy(captured) if c['family']=='arc_wise_route_capacity' else c for c in f['constraints']]
p=state['formulation_package']; original=copy.deepcopy(f)
n=normalize(f,formulation_package=p); c=next(c for c in n['constraints'] if c['family']=='arc_wise_route_capacity')
assert f==original
if sys.argv[3]=='before':
 assert c['indices']==captured['indices'] and c['conditions']==captured['conditions']
 r=render(n);assert r.status=='FAIL' and any("missing a domain: 'a'" in e['message'] for e in r.errors)
else:
 assert c['indices']==['pi in Pi','(a,b) in A(pi)'] and c['conditions']==[]
 assert c['expression_ast']==captured['expression_ast'] and c['expression']==captured['expression']
 assert render(n).status=='PASS'
 assert n['variables']==original['variables'] and n['objective']==original['objective']
 assert normalize(n,formulation_package=p)==n
 # Whitespace and the public Unicode membership glyph are equivalent spellings.
 for spelling in ['(a,b) in A(pi)',' ( a , b ) in A( pi ) ','(a,b)∈A(pi)']:
  v=copy.deepcopy(f);v['constraints']=[dict(copy.deepcopy(captured),conditions=[spelling]) if c['family']=='arc_wise_route_capacity' else c for c in v['constraints']]
  out=normalize(v,formulation_package=p);assert render(out).status=='PASS'
 # The new alias must not bypass mathematical, helper or scope gates.
 mutations=['missing_condition','reversed_arc','other_route','wrong_set','lowercase_set','extra_predicate',
            'missing_route','wrong_route_domain','extra_index','wrong_id','wrong_family','wrong_operator',
            'doubled_capacity','wrong_capacity_indices','reversed_helper','unregistered_helper']
 for kind in mutations:
  v=copy.deepcopy(f);q=copy.deepcopy(p);cc=next(c for c in v['constraints'] if c['family']=='arc_wise_route_capacity');a=cc['expression_ast']
  if kind=='missing_condition':cc['conditions']=[]
  elif kind=='reversed_arc':cc['conditions']=['(b,a) in A(pi)']
  elif kind=='other_route':cc['conditions']=['(a,b) in A(pj)']
  elif kind=='wrong_set':cc['conditions']=['(a,b) in B(pi)']
  elif kind=='lowercase_set':cc['conditions']=['(a,b) in a(pi)']
  elif kind=='extra_predicate':cc['conditions']=['(a,b) in A(pi)','a != b']
  elif kind=='missing_route':cc['indices']=['a','b']
  elif kind=='wrong_route_domain':cc['indices']=['pi in Other','a','b']
  elif kind=='extra_index':cc['indices'].append('k in N')
  elif kind=='wrong_id':cc['id']='OTHER'
  elif kind=='wrong_family':cc['family']='other'
  elif kind=='wrong_operator':a['operator']='eq'
  elif kind=='doubled_capacity':a['right']['body']['factors'].append({'type':'constant','value':2})
  elif kind=='wrong_capacity_indices':a['right']['body']['factors'][1]['indices']=['pi','v']
  elif kind=='reversed_helper':a['left']['arguments'][1:]=reversed(a['left']['arguments'][1:])
  elif kind=='unregistered_helper':q['public_symbolic_helpers']=[]
  before=copy.deepcopy(cc);out=normalize(v,formulation_package=q);rr=next(c for c in out['constraints'] if c['id']==cc['id'])
  assert rr['indices']==before['indices'] and rr['conditions']==before['conditions'],kind
  assert render(out).status=='FAIL',kind
# Reproduce the domain-rendering failure category with a synthetic wording
# variant. The actual failed live candidate text was not supplied.
domain_form=copy.deepcopy(state['formulation'])
domain=next(c for c in domain_form['constraints'] if c['family']=='variable_domains')
domain.update(expression='Variable domains are specified in the variable declarations.',
              expression_ast={'type':'raw','text':'Variable domains are specified in the variable declarations.'},
              uses_variables=[])
from hlrd_safe.formulation.domain_declaration_proof import prove_domain_reference
domain_before=copy.deepcopy(domain_form)
normalized=normalize(domain_form,formulation_package=p)
assert domain_form==domain_before
assert normalized['variables']==domain_before['variables']
assert normalized['domains']==domain_before['domains']
assert normalized['objective']==domain_before['objective']
assert prove_domain_reference(domain,domain_form)['status']==('FAIL' if sys.argv[3]=='before' else 'PASS')
rendered=render(normalized)
if sys.argv[3]=='before':
 assert any(e['type']=='invalid_variable_domain_declaration' for e in rendered.errors),rendered.errors
else:
 assert rendered.status=='PASS',rendered.errors
 assert next(c for c in normalized['constraints'] if c['family']=='variable_domains')['expression_ast']['text']=='Domains are declared in the variables and domains metadata.'
 for kind in ['additional_bound','wrong_domain','mismatched_indices','uses_partial_variables']:
  v=copy.deepcopy(domain_form); c=next(c for c in v['constraints'] if c['family']=='variable_domains')
  if kind=='additional_bound':
   c['expression_ast']['text']+=' Except x must be zero.'
  elif kind=='wrong_domain':
   v['domains'][0]['domain']='integer_nonnegative'
  elif kind=='mismatched_indices':
   v['domains'][0]['indices'].append('unexpected_index')
  elif kind=='uses_partial_variables':
   c['uses_variables']=['x']
  assert prove_domain_reference(c,v)['status']=='FAIL',kind
  assert any(e['type']=='invalid_variable_domain_declaration'
             for e in render(normalize(v,formulation_package=p)).errors),kind
compatibility=[]
for saved in json.loads(Path(sys.argv[4]).read_text()):
 form=saved['formulation']; before=copy.deepcopy(form)
 normalized=normalize(form,formulation_package=saved['formulation_package'])
 outcome=render(normalized)
 assert form==before
 compatibility.append({'run_id':saved['run_id'],'status':outcome.status})
print(json.dumps({'phase':sys.argv[3],'status':'PASS','provider_calls':0,'solver_runs':0,'retained_formulations':compatibility}))
'''
        env = dict(os.environ, PYTHONPATH=str(self.engine / 'src'), PYTHONDONTWRITEBYTECODE='1')
        r = subprocess.run([sys.executable, '-c', code, str(self.state_file), str(FIXTURE), phase, str(self.retained_file)], env=env,
                           cwd=self.engine, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_captured_alias_before_after_and_substantive_negative_controls(self):
        before = self.replay('before')
        self.assertEqual(before['status'], 'PASS')
        # Reproduce the exact saved grounding-overlay identities without the
        # later rendering patch; prospective setup still uses the default below.
        with tempfile.TemporaryDirectory() as t:
            compatibility_engine=Path(t)/'engine'
            shutil.copytree(self.engine,compatibility_engine)
            historical,_=apply(compatibility_engine,'M2',include_arc_scope_alias=False)
            expected=json.loads((ROOT/'reproducibility/qualification/r5_grounding_compatibility.json').read_text())
            expected_hashes=next(r['overlay_hashes'] for r in expected['records'] if r['system']=='M2')
            self.assertEqual([{'path':r['path'],'sha256':r['working_sha256']} for r in historical],expected_hashes)
            self.assertEqual((compatibility_engine/'src/hlrd_safe/formulation/representation_normalizer.py').read_bytes(),self.before_source)
        records, _ = apply(self.engine, 'M2')
        self.assertTrue(any(r['path'].endswith('representation_normalizer.py') for r in records))
        after = self.replay('after')
        self.assertEqual(after['status'], 'PASS')
        self.assertEqual(after['retained_formulations'], before['retained_formulations'])
        self.assertTrue(all(r['status'] == 'PASS' for r in after['retained_formulations']))
        self.assertNotEqual((self.engine / 'src/hlrd_safe/formulation/representation_normalizer.py').read_bytes(), self.before_source)


    def test_settings_guidance_is_injected_only_for_the_recorded_blocker(self):
        # Use the archived prompt builder through the same overlay as fresh M2 runs.
        with tempfile.TemporaryDirectory() as t:
            engine = Path(t) / 'engine'
            from hlrd_safe.evidence import materialize
            materialize(ROOT, 'M2_source', engine)
            apply(engine, 'M2', include_settings_repair=True)
            code = """
import json
from hlrd_safe.coding.code_repair_agent import CodeRepairRequest, build_code_repair_user_prompt

name = 'executable_capacity_orientation_fidelity'
proof = {'evidence': {'reason': 'data normalization depends on unbound execution settings'}}
report = {
    'failed_checks': ['fidelity:' + name],
    'subreports': {'formulation_fidelity': {'checks': {
        name: {'status': 'FAIL', 'evidence': {'capacity_proofs': {'REQ_ARC_CAPACITY': proof}}},
    }}},
}
request = CodeRepairRequest({}, 'fixture', 'candidate', {}, {},
                            {'code_validation_report': report},
                            {'classification': 'implementation_mapping_error'}, [])
payload = json.loads(build_code_repair_user_prompt(request))
guidance = payload['capacity_settings_repair']
assert 'immediately after Model(...)' in guidance
assert 'Preserve merge precedence' in guidance
assert 'passing sparse-map' in guidance
assert payload['mandatory_failed_checks'] == ['fidelity:' + name]
assert payload['current_artifacts']['generated_solver_py'] == 'candidate'
proof['evidence']['reason'] = 'capacity operands or executable coverage not proved'
assert 'capacity_settings_repair' not in json.loads(build_code_repair_user_prompt(request))
"""
            env = dict(os.environ, PYTHONPATH=str(engine / 'src'))
            result = subprocess.run([sys.executable, '-c', code], cwd=engine,
                                    env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
