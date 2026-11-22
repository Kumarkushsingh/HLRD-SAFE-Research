import json
from pathlib import Path
import tempfile
import unittest
from paired_ablation.core import prepare,read,write,Study,Blocked,snapshot_paths
BASE=Path(__file__).resolve().parents[1]
class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.repo=self.base/'repo';self.repo.mkdir()
        (self.repo/'src').mkdir();(self.repo/'src/example.py').write_text('VALUE=1\n');(self.repo/'pyproject.toml').write_text('version="0.5.42.95"\n')
        self.campaign=self.repo/'outputs/main';write(self.repo/'outputs/m2_54295_settings.json',{'campaign':str(self.campaign)})
        write(self.campaign/'experiment_summary.json',{'status':'COMPLETE','validated_feasible_runs':54})
        for profile in ('MH2','MH9','MH17'):
            for offset,sc in enumerate(('standard','hub_failure','route_blockage'),1):
                rid=f'rep1_m2_{(int(profile[2:])-1)*3+offset:04d}_{profile.lower()}_{sc}_rep01'
                context={'scenario':{'type':'normal' if sc=='standard' else sc},'grounding_certificate':{'status':'PASS'},'access_policy':'strict' if sc=='standard' else 'recovery'}
                write(self.campaign/'runs'/rid/'state'/f'{rid}.json',{'pir':{'status':'complete'},'grounded_context':context,'pir_context_compatibility':{'status':'PASS'}})
        self.design=read(BASE/'design.json');self.output=self.base/'study'
    def tearDown(self):self.tmp.cleanup()
    def test_prepare_reads_nine_contexts_without_source_mutation(self):
        before=snapshot_paths(self.repo);result=prepare(self.repo,self.output,self.design,2100000,32768)
        self.assertEqual(result['branch_evaluations'],135);self.assertFalse(result['live_api_calls_started'])
        self.assertEqual(before,snapshot_paths(self.repo));self.assertEqual(len(list((self.output/'contexts').glob('*.json'))),9)
        Study(self.output).validate_sources()
    def test_cannot_write_into_completed_M2(self):
        with self.assertRaises(Blocked):prepare(self.repo,self.repo/'outputs/ablation',self.design,100,100)
        self.assertFalse((self.repo/'outputs/ablation').exists())
    def test_source_guard_blocks_after_engine_change(self):
        prepare(self.repo,self.output,self.design,2100000,32768);(self.repo/'src/example.py').write_text('VALUE=2\n')
        with self.assertRaises(Blocked):Study(self.output).validate_sources()
    def test_existing_study_cannot_be_reset(self):
        prepare(self.repo,self.output,self.design,2100000,32768)
        with self.assertRaises(Blocked):prepare(self.repo,self.output,self.design,2100000,32768)
    def test_incomplete_campaign_blocks_preparation(self):
        write(self.campaign/'experiment_summary.json',{'status':'INCOMPLETE','validated_feasible_runs':53})
        with self.assertRaises(Blocked):prepare(self.repo,self.output,self.design,2100000,32768)
        self.assertFalse(self.output.exists())
    def test_budget_must_be_positive(self):
        with self.assertRaises(Blocked):prepare(self.repo,self.output,self.design,0,32768)
    def test_enrolled_export_omission_is_strictly_frozen_after_prepare(self):
        path=self.repo/'src/hlrd_safe/evidence/sprint5_package.py'
        path.parent.mkdir(parents=True);path.write_text('VALUE=1\n')
        prepare(self.repo,self.output,self.design,2100000,32768)
        Study(self.output).validate_sources()
        path.write_text('VALUE=2\n')
        with self.assertRaises(Blocked):Study(self.output).validate_sources()
if __name__=='__main__':unittest.main()
