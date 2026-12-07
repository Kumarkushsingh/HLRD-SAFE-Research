"""Prospective helper runs bind the engine used by their qualification."""
import argparse
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from reviewer96 import launcher as l, sensitivity
from reviewer96.engine_overlay import M2_REPAIR_REVISION

ROOT=Path(__file__).resolve().parents[1]


class FreshEntryPointBindingTests(unittest.TestCase):
    def test_canary_new_run_persists_qualified_engine_revision(self):
        spec=importlib.util.spec_from_file_location('canary_helper',ROOT/'scripts/qualification/clarification_example.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);work=root/'work';study=root/'study';study.mkdir();engine=work/'engines'/('M2_'+M2_REPAIR_REVISION);engine.mkdir(parents=True)
            l.write_new(engine/'reviewer96_identity.json',{'checker_revision':M2_REPAIR_REVISION})
            q=root/'qualification.json';q.write_text('{}')
            l.write_new(work/'settings_M2.json',{'qualification':str(q)})
            rid='reviewer96_m2_new_canary';plan={'spec':{'run_id':rid},'source_template':{},'source_run_id':'template','source_plan_sha256':'test'}
            (study/'canary.json').write_text('{}')
            with patch.object(l,'WORK',work),patch.object(module,'load',return_value=(study,plan)),patch.object(l,'qualification_env'),patch.object(l,'execute',return_value={'next_action':'await_human_clarification'}) as execute:
                module.run(argparse.Namespace(live=True,study_dir=study))
                ident=execute.call_args.args[1]
                self.assertEqual(ident['engine_revision'],M2_REPAIR_REVISION)
                with l.bound_engine(ident):self.assertEqual(l.engine('M2'),engine)
            self.assertEqual(l.read(work/'runs'/rid/'reviewer96_run.json')['engine_revision'],M2_REPAIR_REVISION)

    def test_sensitivity_new_run_persists_qualified_engine_revision(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);work=root/'work';study=root/'study';study.mkdir();engine=work/'engines'/('M2_'+M2_REPAIR_REVISION);engine.mkdir(parents=True)
            l.write_new(engine/'reviewer96_identity.json',{'checker_revision':M2_REPAIR_REVISION})
            q=root/'qualification.json';q.write_text('{}');l.write_new(work/'settings_M2.json',{'qualification':str(q)})
            rid='reviewer96_m2_new_sensitivity';plan={'points':{'50':{'spec':{'run_id':rid},'source_run_id':'template'}},'source_template':{},'source_plan_sha256':'test','study_id':'test'}
            (study/'study.json').write_text('{}')
            with patch.object(l,'WORK',work),patch.object(sensitivity,'load_study',return_value=(study,plan)),patch.object(l,'qualification_env'),patch.object(l,'execute',return_value={}) as execute:
                sensitivity.run_point(argparse.Namespace(live=True,study_dir=study,W=50))
                ident=execute.call_args.args[1];self.assertEqual(ident['engine_revision'],M2_REPAIR_REVISION)
                with l.bound_engine(ident):self.assertEqual(l.engine('M2'),engine)
            self.assertEqual(l.read(work/'runs'/rid/'reviewer96_run.json')['engine_revision'],M2_REPAIR_REVISION)
