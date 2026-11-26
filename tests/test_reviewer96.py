import argparse
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from reviewer96 import launcher as l
from reviewer96.render import docker_tex_command

class ReviewerTests(unittest.TestCase):
    def test_live_requires_explicit_action(self):
        with self.assertRaisesRegex(ValueError, '--live'):l.start(argparse.Namespace(live=False))
    def test_resume_requires_explicit_action(self):
        with self.assertRaisesRegex(ValueError, '--live'):l.resume(argparse.Namespace(live=False))
    def test_no_inherited_approval_or_qualification(self):
        with patch.dict(os.environ, {'HLRD_SAFE_HITL_DECISION':'old','HLRD_SAFE_NAMED_QUALIFICATION':'old','PYTHONPATH':'old'}):e=l.clean_env()
        for k in ('HLRD_SAFE_HITL_DECISION','HLRD_SAFE_NAMED_QUALIFICATION','PYTHONPATH'):self.assertNotIn(k,e)
    def test_restore_and_templates_all_systems_when_asset_available(self):
        if not (l.ROOT/'artifacts/published-evidence.zip').exists():self.skipTest('large asset not installed')
        for system in l.SYSTEMS:
            identity=l.restore(system);self.assertGreater(len(identity['files']),2000)
            source,_=l.template(system,'MH1','standard');old=json.dumps(source,sort_keys=True)
            fresh,sourceid=l.fresh_spec(system,source,'explicit-model','https://example.org/v1')
            self.assertEqual(json.dumps(source,sort_keys=True),old)
            for key in ('prompt','repair_budget','scenario_payload','solver_config','configuration'):self.assertEqual(fresh[key],source[key])
            self.assertNotEqual(fresh['run_id'],sourceid)
            self.assertEqual(fresh['metadata']['cohort_role'],'not_for_paper')
            self.assertNotIn('execution_authorized',fresh['metadata'])
    def test_external_or_published_run_cannot_resume(self):
        with self.assertRaisesRegex(ValueError,'Only fresh'):l.checked_run(l.ROOT/'results/published/M2')
    def test_runtime_tamper_refused(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'x').write_text('changed')
            l.write_new(p/'reviewer96_identity.json',{'system':'M2','files':[{'path':'x','sha256':'0'*64}]})
            with patch.object(l,'engine',return_value=p),self.assertRaisesRegex(ValueError,'changed'):l.verify_engine('M2')
    def test_unique_outputs(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.json';l.write_new(p,{'a':1})
            with self.assertRaises(FileExistsError):l.write_new(p,{'a':2})
    def test_pdf_sandbox(self):
        cmd=docker_tex_command(['tex','-no-shell-escape','review.tex'],Path('/tmp/test'),'sha256:abc')
        for flag in ('none','--read-only','-no-shell-escape'):self.assertIn(flag,cmd)
        self.assertNotIn('OPENAI_API_KEY',' '.join(cmd));self.assertNotIn('GRB_LICENSE_FILE',' '.join(cmd))
    def test_pdf_windows_uid_fallback(self):
        with patch('reviewer96.render.os.getuid',create=True) as uid:
            uid.return_value=10001
            self.assertIn('10001:', ' '.join(docker_tex_command(['tex'],Path('/tmp/test'),'sha256:abc')))
    def test_runtime_inputs_and_fixture_provenance(self):
        for row in l.read(l.ROOT/'release/5.42.96/input_provenance.json')['files']:
            p=(l.ROOT/'release/5.42.96/runtime_inputs'/row['path']) if row['path'].startswith('data/') else l.ROOT/row['path']
            self.assertEqual(l.sha(p) if p.exists() else l.hashlib.sha256(l.gzip.decompress(Path(str(p)+'.gz').read_bytes())).hexdigest(),row['sha256'])
    def test_offline_suite_counts_and_splits(self):
        m=json.loads(l.fixture_bytes('verifier'));self.assertEqual(len(m['cases']),90)
        counts={}
        for r in m['cases']:counts[r['split']]=counts.get(r['split'],0)+1
        self.assertEqual(sorted(counts.values()),[30,60])
        self.assertEqual(len(json.loads(l.fixture_bytes('firewall'))['fixtures']),36)
    def test_no_shell_execution_in_launcher(self):self.assertNotIn('shell=True',(l.ROOT/'reviewer96/launcher.py').read_text())
if __name__=='__main__':unittest.main()
