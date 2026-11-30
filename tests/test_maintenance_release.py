"""Maintenance releases preserve scientific sources and require bounded metadata changes."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import io
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_maintenance_release as builder
import check_release_target as target
import verify_phase1_freeze as freeze
import prepare_maintenance_release as draft


class MaintenanceReleaseTests(unittest.TestCase):
    def test_unpublished_draft_is_resolved_without_a_tag_endpoint(self):
        record={'id':123,'tag_name':'v0.1.1','draft':True,'assets':[]}
        with patch.object(draft,'command',return_value=json.dumps([[record]])) as call:
            self.assertEqual(draft.find_release('owner/repo','v0.1.1'),record)
            self.assertIn('repos/owner/repo/releases?per_page=100',call.call_args.args)
            self.assertNotIn('releases/tags',str(call.call_args))

    def test_upload_addresses_draft_by_id_and_sends_exact_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'source file.zip';path.write_bytes(b'ZIP bytes')
            with patch.dict(os.environ,GH_TOKEN='test-token'), patch.object(draft,'urlopen') as call:
                call.return_value.__enter__.return_value=io.BytesIO(b'{"id":1}')
                self.assertEqual(draft.upload_asset('owner/repo',{'id':123,'draft':True},path),{'id':1})
                request=call.call_args.args[0]
                self.assertEqual(request.full_url,'https://uploads.github.com/repos/owner/repo/releases/123/assets?name=source%20file.zip')
                self.assertEqual(request.data,b'ZIP bytes')
                self.assertEqual(request.method,'POST')
            with self.assertRaisesRegex(ValueError,'UPLOAD_REQUIRES_DRAFT'):
                draft.upload_asset('owner/repo',{'id':123,'draft':False},path)

    def test_only_an_empty_ancestor_draft_can_be_retargeted(self):
        record={'draft':True,'assets':[]}
        self.assertTrue(draft.can_retarget_empty_draft(record,True))
        self.assertFalse(draft.can_retarget_empty_draft(record,False))
        self.assertFalse(draft.can_retarget_empty_draft(dict(record,assets=[{'id':1}]),True))
        self.assertFalse(draft.can_retarget_empty_draft(dict(record,draft=False),True))

    def test_freeze_metadata_loads_under_a_non_utf8_locale(self):
        env=dict(os.environ,LC_ALL='C',LANG='C',PYTHONCOERCECLOCALE='0')
        result=subprocess.run([sys.executable,'-X','utf8=0',str(ROOT/'scripts/verify_phase1_freeze.py'),
                               '--repository',str(ROOT)],env=env,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr.decode('utf-8',errors='replace'))

    def test_candidate_never_implies_publication_permission(self):
        config=json.loads((ROOT/builder.CONFIG).read_text(encoding='utf-8'))
        builder.validate_candidate(config)
        for key,value in [('preparation_authorized',False),('publication_authorized',True),('tagging_authorized',True),('tag','v0.2.0')]:
            altered=dict(config);altered[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):builder.validate_candidate(altered)

    def test_maintenance_cannot_include_scientific_changes(self):
        builder.validate_scope(['figures/figure4_framework.pdf','README.md'])
        for path in ['results/published/M2/M2.jsonl','reviewer96/continuation.py','artifacts/asset.json']:
            with self.subTest(path=path),self.assertRaisesRegex(ValueError,'UNREVIEWED_MAINTENANCE_CHANGE'):
                builder.validate_scope(['README.md',path])

    def test_metadata_revision_cannot_authorize_an_engine(self):
        config=json.loads((ROOT/builder.CONFIG).read_text(encoding='utf-8'))
        row={'path':'src/engine.py'}
        with self.assertRaisesRegex(ValueError,'UNAUTHORIZED_MAINTENANCE_METADATA'):
            freeze.apply_maintenance_metadata([row],[{'path':row['path']}],config)

    def test_new_tag_routing_does_not_accept_the_old_tag(self):
        self.assertEqual(target.parse_target('a'*40+' refs/tags/v0.1.1\n','v0.1.1'),'a'*40)
        with self.assertRaisesRegex(ValueError,'UNEXPECTED_REMOTE_TAG_RECORD'):
            target.parse_target('a'*40+' refs/tags/v0.1.0\n','v0.1.1')


if __name__=='__main__':unittest.main()
