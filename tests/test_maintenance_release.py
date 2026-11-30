"""Maintenance releases preserve scientific sources and require bounded metadata changes."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import build_maintenance_release as builder
import check_release_target as target
import verify_phase1_freeze as freeze


class MaintenanceReleaseTests(unittest.TestCase):
    def test_candidate_never_implies_publication_permission(self):
        config=json.loads((ROOT/builder.CONFIG).read_text())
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
        config=json.loads((ROOT/builder.CONFIG).read_text())
        row={'path':'src/engine.py'}
        with self.assertRaisesRegex(ValueError,'UNAUTHORIZED_MAINTENANCE_METADATA'):
            freeze.apply_maintenance_metadata([row],[{'path':row['path']}],config)

    def test_new_tag_routing_does_not_accept_the_old_tag(self):
        self.assertEqual(target.parse_target('a'*40+' refs/tags/v0.1.1\n','v0.1.1'),'a'*40)
        with self.assertRaisesRegex(ValueError,'UNEXPECTED_REMOTE_TAG_RECORD'):
            target.parse_target('a'*40+' refs/tags/v0.1.0\n','v0.1.1')


if __name__=='__main__':unittest.main()
