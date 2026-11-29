"""Regression for the export filter excluding a real Python package named evidence."""
import unittest
from paired_ablation.core import compare_source_inventory,KNOWN_EXPORT_OMISSIONS
class ExportOmissionTests(unittest.TestCase):
    def test_exact_uploaded_source_still_passes(self):
        self.assertEqual(compare_source_inventory({'src/core.py':'a'},{'src/core.py':'a'})['status'],'PASS')
    def test_only_identified_omissions_can_be_enrolled(self):
        expected={'src/core.py':'a'};actual={**expected,**{p:'local_hash' for p in KNOWN_EXPORT_OMISSIONS}}
        report=compare_source_inventory(expected,actual)
        self.assertEqual(report['status'],'PASS')
        self.assertEqual(report['locally_enrolled_export_omissions'],{p:'local_hash' for p in sorted(KNOWN_EXPORT_OMISSIONS)})
    def test_changed_uploaded_engine_file_remains_blocked(self):
        expected={'src/core.py':'a'};actual={'src/core.py':'changed',**{p:'local' for p in KNOWN_EXPORT_OMISSIONS}}
        report=compare_source_inventory(expected,actual)
        self.assertEqual(report['status'],'BLOCKED');self.assertEqual(report['changed_or_missing'],['src/core.py'])
    def test_missing_uploaded_engine_file_remains_blocked(self):
        self.assertEqual(compare_source_inventory({'src/core.py':'a'}, {})['status'],'BLOCKED')
    def test_other_additional_source_file_remains_blocked(self):
        expected={'src/core.py':'a'};report=compare_source_inventory(expected,{**expected,'src/hlrd_safe/evidence/unknown.py':'b'})
        self.assertEqual(report['status'],'BLOCKED');self.assertEqual(report['unexpected_additions'],['src/hlrd_safe/evidence/unknown.py'])
    def test_omission_exception_cannot_override_a_supplied_baseline(self):
        path=next(iter(KNOWN_EXPORT_OMISSIONS));report=compare_source_inventory({path:'old'},{path:'changed'})
        self.assertEqual(report['status'],'BLOCKED');self.assertEqual(report['changed_or_missing'],[path])
if __name__=='__main__':unittest.main()
