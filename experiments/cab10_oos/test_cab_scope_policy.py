"""Offline tests, no provider or solver calls."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cab_scope_policy import FIELD, VERSION, clarify, install


class ScopeTests(unittest.TestCase):
    def test_only_added_field_and_idempotence(self):
        data = {"frozen_formulation": {"constraints": [{"expression": "sum x = p"}]},
                "verified_data_interface": {"N":[1,2], "candidate_hubs":[1]},
                "frozen_formulation_sha256":"unchanged"}
        for raw in (json.dumps(data), json.dumps(data, indent=2)+"\n"):
            actual = clarify(raw)
            parsed = json.loads(actual)
            self.assertEqual(parsed.pop(FIELD)["version"], VERSION)
            self.assertEqual(parsed, data)
            self.assertEqual(clarify(actual), actual)
            self.assertTrue(actual.startswith(raw[:len(raw.rstrip())-1]))

    def test_scope_equivalence_and_guard(self):
        for h in ([1,2,3], [1,3]):
            n = [1,2,3]
            for x in range(8):
                opened = {k: (x >> (k-1)) & 1 for k in n}
                if all(opened[k]==0 for k in set(n)-set(h)):
                    self.assertEqual(sum(opened.values()), sum(opened[k] for k in h))
        output = json.loads(clarify("{}"))[FIELD]["explanation"]
        self.assertIn("vacuous", output)
        self.assertIn("do not omit", output)
        self.assertIn("Escalate genuine inconsistencies", output)

    def test_existing_field_conflict_rejected(self):
        with self.assertRaises(ValueError):
            clarify(json.dumps({FIELD:"different"}))
        with self.assertRaises(ValueError):
            clarify("[]")

    def test_two_native_prompt_builders_and_receipts(self):
        from hlrd_safe.coding import codegen_prompt_builder as gen
        from hlrd_safe.coding import code_repair_agent as rep
        raw = '{"frozen_formulation_sha256":"same","requirements":{"a":true}}'
        with tempfile.TemporaryDirectory() as td:
            with patch.object(gen,"build_codegen_user_prompt",return_value=raw) as g, \
                 patch.object(rep,"build_code_repair_user_prompt",return_value=raw) as r:
                install(Path(td))
                for wrapped in (gen.build_codegen_user_prompt, rep.build_code_repair_user_prompt):
                    p = json.loads(wrapped("unchanged argument"))
                    self.assertEqual(p.pop(FIELD)["version"], VERSION)
                    self.assertEqual(p,json.loads(raw))
                g.assert_called_once_with("unchanged argument")
                r.assert_called_once_with("unchanged argument")
            records = [json.loads(line) for line in (Path(td)/"artifacts"/"cab_candidate_hub_prompt_receipts.jsonl").read_text().splitlines()]
            self.assertEqual([x["stage"] for x in records],["coding_generation","coding_repair"])
            self.assertTrue(all(not x["mathematical_content_changed"] for x in records))


if __name__ == "__main__":
    unittest.main()
