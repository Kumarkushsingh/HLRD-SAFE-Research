import ast
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l
from reviewer96.engine_overlay import apply, REVISION, M2_RENDER_REVISION
from reviewer96.overlays.route_arc_copy_proof import expose_readonly_route_arc_copies

BASE = '''
def _require(context, key):
    if key not in context:
        raise KeyError(f"missing {key}")
    return context[key]

def _copy(mapping):
    return dict(mapping)

def build_compact_hlrd_model(context):
    N = context['N']
    non_candidate_hubs = set(N) - set(context['candidate_hubs'])
    raw = _require(context, 'route_arcs')
    route_arcs = _copy(raw)
    total = 0
    for pi in route_arcs:
        for a, b in route_arcs[pi]:
            total += a + b
    return total
'''


def changed(source):
    original=ast.parse(source)
    view=expose_readonly_route_arc_copies(original)
    return ast.dump(view)!=ast.dump(original)


class RouteArcCopyTests(unittest.TestCase):
    def test_leaf_copy_helper_and_mandatory_getter(self):
        self.assertTrue(changed(BASE))

    def test_direct_builtin_copy(self):
        self.assertTrue(changed(BASE.replace('_copy(raw)',"dict(context['route_arcs'])")))

    def test_direct_copy_of_verified_alias(self):
        self.assertTrue(changed(BASE.replace('_copy(raw)','dict(raw)')))

    def test_direct_subscript_getter(self):
        self.assertTrue(changed(BASE.replace("_require(context, 'route_arcs')","context['route_arcs']")))

    def test_original_ast_is_not_rewritten(self):
        tree=ast.parse(BASE);before=ast.dump(tree)
        expose_readonly_route_arc_copies(tree)
        self.assertEqual(ast.dump(tree),before)

    def test_unknown_copy_operations_fail_closed(self):
        variants=[
            BASE.replace('return dict(mapping)',"return {k:v for k,v in mapping.items() if k != 1}"),
            BASE.replace('return dict(mapping)',"return {k:[] for k in mapping}"),
            BASE.replace('return dict(mapping)',"return dict(mapping, fabricated=[])"),
            BASE.replace('return dict(mapping)',"mapping.clear()\n    return dict(mapping)"),
            BASE.replace("_require(context, 'route_arcs')","context.get('route_arcs', {})"),
            BASE.replace('return context[key]',"return {}"),
            BASE.replace('return dict(mapping)',"return unknown(mapping)"),
        ]
        for text in variants:
            with self.subTest(source=text):self.assertFalse(changed(text))

    def test_mutation_and_identity_observation_fail_closed(self):
        statements=[
            'route_arcs.clear()', 'raw.clear()', 'route_arcs.pop(1)',
            'route_arcs[1] = []', 'del route_arcs[1]',
            'arcs = route_arcs[1]\n    arcs.append((1,2))',
            'arcs = raw[1]\n    arcs[0] = (9,9)',
            'for arc in route_arcs[1]:\n        arc[0] = 9',
            'for arcs in route_arcs.values():\n        arcs.clear()',
            'for key, arcs in raw.items():\n        arcs.reverse()',
            'leak = [route_arcs[1]]\n    opaque(leak)',
            'opaque(route_arcs)', 'same = route_arcs is raw',
            'identity = id(route_arcs)',
            "context['route_arcs'][1] = []",
            'route_arcs = {}', 'raw = {}',
        ]
        for statement in statements:
            with self.subTest(statement=statement):
                self.assertFalse(changed(BASE.replace('    total = 0','    '+statement+'\n    total = 0')))

    def test_shadowed_builtins_and_helpers_fail_closed(self):
        for prefix in ('dict = evil\n','from other import dict\n','from builtins import dict\n',
                       'import builtins\n','_copy = evil\n'):
            with self.subTest(prefix=prefix):self.assertFalse(changed(prefix+BASE))
        self.assertFalse(changed(BASE.replace('def _copy(mapping):','def _copy(mapping=dict()):')))
        self.assertFalse(changed(BASE.replace('def _copy(mapping):','@decorator\ndef _copy(mapping):')))
        self.assertFalse(changed(BASE.replace('return dict(mapping)',"setattr(builtins, 'dict', evil)\n    return dict(mapping)")))

    def test_mutable_map_escape_fail_closed(self):
        self.assertFalse(changed(BASE.replace('    return total','    return route_arcs')))
        self.assertFalse(changed(BASE.replace('    return total','    return (total, raw)')))
        self.assertFalse(changed(BASE.replace('    total = 0','    def retained():\n        return raw\n    total = 0')))

    def test_only_verified_gurobi_parameter_setters_are_unrelated(self):
        source = 'import gurobipy as gp\n' + BASE.replace(
            '    total = 0',
            '    model = gp.Model("test")\n    setattr(model.Params, "OutputFlag", 0)\n    total = 0')
        self.assertTrue(changed(source))
        for text in (
            source.replace('setattr(model.Params, "OutputFlag", 0)', 'setattr(builtins, "dict", evil)'),
            'import other as gp\n' + source,
            source.replace('gp.Model("test")', 'unknown_model()'),
            'setattr = evil\n' + source,
            'alias = setattr\n' + source,
            source.replace('gp.Model("test")', 'getattr(gp, "Model")("test")'),
        ):
            with self.subTest(source=text):
                self.assertFalse(changed(text))

    def test_versioned_engine_directories_preserve_previous_engines(self):
        with tempfile.TemporaryDirectory() as t,patch.object(l,'WORK',Path(t)):
            self.assertEqual(l.engine('M1').name,'M1_'+REVISION)
            self.assertEqual(l.engine('M2').name,'M2_'+M2_RENDER_REVISION)
            self.assertEqual(l.engine('M0').name,'M0')

    def test_archived_engines_and_uploaded_fixture_replayed_when_asset_available(self):
        if not (l.ROOT/'artifacts/published-evidence.zip').is_file():
            self.skipTest('large asset not installed')
        fixture=l.ROOT/'tests/fixtures/reviewer96_route_copy/repair3_generated_solver.py'
        before=fixture.read_bytes()
        self.assertEqual(hashlib.sha256(before).hexdigest(),
                         '09a8831b19d0dc12251307dcf7a18d698aaf2749550d2d1202705cf466afbcc9')
        from hlrd_safe.evidence import catalog
        import zipfile
        c=catalog(l.ROOT)
        with tempfile.TemporaryDirectory() as td,zipfile.ZipFile(l.ROOT/'artifacts/published-evidence.zip') as z:
            for system,group in [('M1','M1_original_source'),('M2','M2_source')]:
                root=Path(td)/system
                for row in c['groups'][group]['files']:
                    if row['path'].startswith('src/') and row['path'].endswith('.py'):
                        p=root/row['path'];p.parent.mkdir(parents=True,exist_ok=True)
                        data=z.read('objects/'+row['sha256'])
                        self.assertEqual(hashlib.sha256(data).hexdigest(),row['sha256'])
                        p.write_bytes(data)
                code=('import json,sys;from pathlib import Path;'
                      'from hlrd_safe.coding.codegen_validator import check_scenario_grounding_overrides as check;'
                      'print(json.dumps(check(Path(sys.argv[1]).read_text())))')
                env=dict(os.environ,PYTHONPATH=str(root/'src'))
                def replay():
                    result=subprocess.run([sys.executable,'-c',code,str(fixture)],
                         env=env,capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    return __import__('json').loads(result.stdout)
                self.assertEqual(replay()['status'],'FAIL')
                records,added=apply(root,system,include_arc_scope_alias=False)
                self.assertTrue(records);self.assertEqual(len(added),1)
                report=replay();self.assertEqual(report['status'],'PASS')
                self.assertEqual(report['route_arc_copy_proof_version'],'grounded_route_arc_dict_copy_54296_v1')
                self.assertEqual(fixture.read_bytes(),before)
