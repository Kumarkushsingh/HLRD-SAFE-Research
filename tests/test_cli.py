import unittest
from hlrd_safe.cli import build_parser


class CliContractTests(unittest.TestCase):
    def test_expected_commands_exist(self):
        parser = build_parser()
        sub = next(action for action in parser._actions if action.dest == "command")
        self.assertEqual(
            set(sub.choices),
            {
                "doctor",
                "show-results",
                "verify-evidence",
                "replay-evidence",
                "reproduce-results",
                "materialize-historical",
                "export-case",
                "verify-case-export",
                "show-policies",
                "audit-research-records",
                "audit-ablation",
                "audit-adjudications",
                "audit-ablation-source",
            },
        )

    def test_case_inspection_arguments_parse(self):
        args = build_parser().parse_args([
            "show-results",
            "--system", "M1",
            "--view", "original",
            "--case-id", "rep1_m1_0001_mh1_standard_rep01",
        ])
        self.assertEqual(args.command, "show-results")
        self.assertEqual(args.system, "M1")
        self.assertEqual(args.view, "original")
        self.assertEqual(args.case_id, "rep1_m1_0001_mh1_standard_rep01")

    def test_case_export_arguments_parse(self):
        args = build_parser().parse_args([
            "export-case",
            "--system", "M2",
            "--case-id", "rep1_m2_0001_mh1_standard_rep01",
            "--output", "case-evidence.zip",
        ])
        self.assertEqual(args.command, "export-case")
        self.assertEqual(args.system, "M2")
        self.assertEqual(args.case_id, "rep1_m2_0001_mh1_standard_rep01")
        self.assertEqual(args.output, "case-evidence.zip")

    def test_case_export_verification_arguments_parse(self):
        args = build_parser().parse_args([
            "verify-case-export",
            "--archive", "case-evidence.zip",
        ])
        self.assertEqual(args.command, "verify-case-export")
        self.assertEqual(args.archive, "case-evidence.zip")
