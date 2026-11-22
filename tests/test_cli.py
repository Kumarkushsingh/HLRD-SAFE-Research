import unittest
from hlrd_safe.cli import build_parser

class CliContractTests(unittest.TestCase):
    def test_expected_commands_exist(self):
        parser=build_parser()
        sub=next(a for a in parser._actions if a.dest=='command')
        self.assertEqual(set(sub.choices),{'doctor','show-results','verify-evidence','replay-evidence','reproduce-results','materialize-historical','show-policies'})
