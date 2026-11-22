"""Offline adapter tests against the user's actual 5.42.95 engine fixtures."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from paired_ablation.engine import NativeEngine
from hlrd_safe.llm.openai_client import MockLLMClient
from tests.test_semantic_category_checker import sample_pir
from tests.test_structural_invariant_checker import formulation_for_structural_checker,sample_context_summary

class NativeTests(unittest.TestCase):
    def setUp(self):
        self.engine=NativeEngine({'model':'gpt-5.6-terra','max_output_tokens':32768,'reasoning_effort':'medium','provider_base_url':'https://api.scalemax.pro/token/v1'})
        self.ctx={'pir':sample_pir(),'grounded_context':sample_context_summary()}
        self.f=formulation_for_structural_checker()
    def test_real_normalizer_verifiers_renderer(self):
        state,handlers=self.engine.assemble('offline',self.ctx,{'formulation':self.f})
        result=self.engine.assess(state,handlers)
        self.assertTrue(result['assessment']['automatic_pass'])
        self.assertEqual(result['assessment']['cvr_percent'],0)
        self.assertFalse(state.solver_executed)
    def test_genuine_wrong_objective_rejected(self):
        self.f['objective']['sense']='maximize'
        state,handlers=self.engine.assemble('offline',self.ctx,{'formulation':self.f})
        result=self.engine.assess(state,handlers)
        self.assertFalse(result['assessment']['automatic_pass'])
        self.assertGreater(result['assessment']['cvr_percent'],0)
    def test_fresh_planning_interface(self):
        state,_=self.engine.assemble('offline',self.ctx)
        package=state.formulation_package
        plan={'variables_to_use':[x['symbol'] for x in package['variables']],'objective_components':[x['requirement_id'] for x in package['objective_requirements']],'constraint_family_plan':[x['family'] for x in package['constraint_requirements']],'assumptions_used':[],'unresolved_items':[]}
        self.engine.client=MockLLMClient(json.dumps(plan))
        result=self.engine.plan('offline',self.ctx)
        self.assertEqual(result['formulation_plan']['status'],'PASS')
    def test_initial_generation_actual_handler(self):
        self.engine.client=MockLLMClient(json.dumps(self.f))
        result=self.engine.generate('offline',self.ctx,{'formulation_plan':{'status':'PASS'}})
        self.assertTrue(result['assessment']['automatic_pass'])
        self.assertEqual(result['repair_attempts'],[])
    def test_automatic_repair_uses_actual_handler(self):
        wrong=copy.deepcopy(self.f);wrong['objective']['sense']='maximize'
        state,h=self.engine.assemble('offline',self.ctx,{'formulation':wrong})
        saved=self.engine.assess(state,h)
        self.engine.client=MockLLMClient(json.dumps(self.f))
        result=self.engine.repair('offline',self.ctx,saved,None)
        self.assertTrue(result['assessment']['automatic_pass'])
        self.assertEqual(len(result['repair_attempts']),1)
        self.assertIsNone(result['repair_attempts'][0]['human_feedback'])
    def test_human_repair_preserves_feedback(self):
        wrong=copy.deepcopy(self.f);wrong['objective']['sense']='maximize'
        state,h=self.engine.assemble('offline',self.ctx,{'formulation':wrong})
        saved=self.engine.assess(state,h)
        self.engine.client=MockLLMClient(json.dumps(self.f))
        feedback={'reviewer_name':'Offline fixture','reviewer_role':'test','comments':'Objective must minimise transport cost.','issues':[{'issue_id':'objective_sense','category':'S2','affected_elements':['OBJ_TOTAL_COST'],'observed_interpretation':'Maximises cost','intended_interpretation':'Minimises cost','required_change':'Correct the objective sense'}],'required_revisions':['Minimise transport cost']}
        result=self.engine.repair('offline',self.ctx,saved,feedback)
        self.assertTrue(result['assessment']['automatic_pass'])
        self.assertIsNotNone(result['repair_attempts'][-1]['human_feedback'])
    def test_real_dossier_can_display_failed_A2(self):
        self.f['objective']['sense']='maximize'
        state,h=self.engine.assemble('offline',self.ctx,{'formulation':self.f});saved=self.engine.assess(state,h)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'review.md'
            self.engine.dossier(path,{'candidate_id':'offline','phase':'initial','formulation_sha256':'h','A2_history_sha256':'h2','reviewed_state_sha256':'h3','state':saved,'grounding':self.ctx})
            self.assertIn('FAIL',path.read_text())
            self.assertNotIn('A2plus',path.read_text())

    def test_invalid_json_is_not_a_replacement_draw(self):
        self.engine.client=MockLLMClient('not JSON')
        result=self.engine.generate('offline',self.ctx,{'formulation_plan':{'status':'PASS'}})
        self.assertFalse(result['available']);self.assertIsNone(result['assessment']['cvr_percent'])
    def test_failed_planning_has_no_initial_generation_call(self):
        self.engine.client=MockLLMClient('{}')
        plan=self.engine.plan('offline',self.ctx)
        self.assertFalse(plan['available']);calls=len(self.engine.client.calls)
        result=self.engine.generate('offline',self.ctx,plan)
        self.assertFalse(result['available']);self.assertEqual(calls,len(self.engine.client.calls))

if __name__=='__main__':unittest.main()
