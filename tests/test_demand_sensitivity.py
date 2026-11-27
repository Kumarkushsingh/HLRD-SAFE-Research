import argparse,csv,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from reviewer96 import sensitivity as study
ROOT=Path(__file__).resolve().parents[1]
STUDY=ROOT/'experiments/demand_sensitivity'

class DemandSensitivityTests(unittest.TestCase):
    def test_complete_saved_replay_without_live_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'replay'
            env={k:v for k,v in os.environ.items() if k not in ('OPENAI_API_KEY','GRB_LICENSE_FILE')}
            cmd=[sys.executable,str(STUDY/'reproduce.py'),'--output',str(out)]
            result=subprocess.run(cmd,env=env,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            with (out/'sensitivity.csv').open() as f:rows=list(csv.DictReader(f))
            self.assertEqual([float(r['W']) for r in rows],[50,75,100,125,150])
            self.assertEqual([float(r['fleet']) for r in rows],[2,3,4,6,8])
            self.assertTrue(all(r['original_breakdown_consistent']=='True' for r in rows))
            self.assertTrue(rows[-1]['run_id'].endswith('94bd072592'))
            audit=json.loads((out/'AUDIT.json').read_text())
            self.assertEqual(audit['indexed_files_verified'],239)
            self.assertTrue(all(r['primal_replay']['aggregate']['failed_constraint_families']==0 for r in audit['sensitivity_runs']))
            self.assertTrue((out/'sensitivity.svg').is_file())
            self.assertNotEqual(subprocess.run(cmd,capture_output=True,text=True).returncode,0)
    def test_changed_archive_blocks_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            changed=Path(tmp)/'changed.zip';changed.write_bytes(b'changed')
            out=Path(tmp)/'output'
            r=subprocess.run([sys.executable,str(STUDY/'reproduce.py'),'--output',str(out),'--evidence',str(changed)],capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0);self.assertIn('identity differs',r.stderr)
            self.assertFalse(out.exists())
    def test_live_execution_is_explicit(self):
        with patch.object(study.l,'execute') as execute:
            with self.assertRaisesRegex(ValueError,'--live'):study.run_point(argparse.Namespace(live=False))
            execute.assert_not_called()
    def test_design_and_no_inherited_reference(self):
        source={'instance':{'normal_reference_objective':12718.4},'repair_budget':{'code_repairs':3},'metadata':{'reference_binding_verified':True,'scientific_grounding_binding':{},'reasoning_effort':'medium','worker_image':'old'}}
        def fresh(*args):
            import copy
            result=copy.deepcopy(source);result['run_id']='fresh';return result,'old'
        with patch.object(study.l,'fresh_spec',side_effect=fresh):
            for w in study.WEIGHTS:
                spec,_=study.make_spec(source,w,'gpt-5.6-terra','https://api.scalemax.pro/token/v1','test')
                self.assertEqual(spec['instance']['controls'],{'W':float(w),'p':3,'T_a':7.0,'T_h':11.0})
                self.assertNotIn('normal_reference_objective',spec['instance'])
                self.assertNotIn('reference_binding_verified',spec['metadata'])
                self.assertNotIn('worker_image',spec['metadata'])
                self.assertIn(f'W={w}',spec['prompt'])
                self.assertEqual(spec['metadata']['reasoning_effort'],'medium')
                self.assertEqual(spec['scenario_payload']['blocked_arcs'],[])
        self.assertTrue(source['metadata']['reference_binding_verified'])
    def test_placeholder_and_credential_endpoint_blocked(self):
        for model,url in [('YOUR_MODEL','https://example.org'),('real','https://user:secret@example.org')]:
            with self.assertRaises(ValueError):study.make_spec({},150,model,url,'test')
    def test_study_plan_tampering_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);plan={'weights':list(study.WEIGHTS),'controls':study.CONTROLS}
            study.l.write_new(p/'study.json',plan)
            study.l.write_new(p/'study_binding.json',{'sha256':study.l.sha(p/'study.json')})
            study.load_study(p)
            plan['weights'][0]=49;(p/'study.json').write_text(json.dumps(plan))
            with self.assertRaisesRegex(ValueError,'changed'):study.load_study(p)

if __name__=='__main__':unittest.main()
