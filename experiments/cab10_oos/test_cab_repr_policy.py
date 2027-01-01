"""Offline tests. Run with PYTHONPATH pointing at each byte-exact engine/src."""
import copy
import json
import unittest
from unittest.mock import patch

from cab_repr_policy import SOURCE_SCOPE, TARGET_SCOPE, install, normalize


def ref(symbol, *indices):
    return {"type": "reference", "symbol": symbol, "indices": list(indices)}


def fixture():
    return {"sets": {k: {"symbol": k} for k in ("Pi", "V_pi")},
            "constraints": [{
                "id": "REQ_ARC_CAPACITY", "family": "arc_wise_route_capacity",
                "expression": "flow_on_arc(pi,a,b) <= sum_{v in V_pi} Q_v[v] * u[v,pi]",
                "expression_ast": {"type": "relation", "operator": "le",
                    "left": {"type": "function", "name": "flow_on_arc",
                             "arguments": [ref(x) for x in ("pi", "a", "b")]},
                    "right": {"type": "sum", "index": "v", "domain": "V_pi",
                              "body": {"type": "product",
                                       "factors": [ref("Q_v","v"), ref("u","v","pi")]}}},
                "indices": SOURCE_SCOPE.copy(), "conditions": [],
                "uses_sets": ["Pi","V_pi"], "uses_variables": ["f","u"],
                "uses_parameters": ["Q_v"]}],
            "generation_metadata": {}}


def contract():
    return {"public_symbolic_helpers": [
        {"name": "flow_on_arc", "arguments": ["pi","a","b"], "arity": 3}]}


class RepresentationTests(unittest.TestCase):
    def test_exact_alias_and_only_indices(self):
        f = fixture()
        before = copy.deepcopy(f)
        a = normalize(f, contract())
        self.assertEqual(before, f)
        self.assertEqual(a["constraints"][0]["indices"], TARGET_SCOPE)
        expected = copy.deepcopy(f)
        expected["constraints"][0]["indices"] = TARGET_SCOPE
        self.assertEqual(a["constraints"], expected["constraints"])
        self.assertFalse(a["generation_metadata"]["cab_representation_normalizations"][0]
                         ["mathematical_content_changed"])
        self.assertEqual(normalize(a, contract()), a)

    def test_unregistered_helper(self):
        f = fixture()
        self.assertEqual(normalize(f, {}), f)

    def test_invalid_relation_and_helper_arguments(self):
        for mutator in (lambda c: c["expression_ast"].update(operator="ge"),
                        lambda c: c["expression_ast"]["left"]["arguments"].reverse(),
                        lambda c: c["expression_ast"]["right"]["body"]["factors"].append(ref("x","a","b"))):
            f = fixture()
            mutator(f["constraints"][0])
            self.assertEqual(normalize(f, contract()), f)

    def test_unapproved_scope_or_id_unchanged(self):
        for mutate in (lambda c: c.update(indices=["pi in Pi","(a,b) in made_up(pi)"]),
                       lambda c: c.update(conditions=["a != b"]),
                       lambda c: c.update(id="UNKNOWN_REQUIREMENT"),
                       lambda c: c.update(family="unrelated"),
                       lambda c: c.update(indices=SOURCE_SCOPE+["h in N"])):
            f = fixture()
            mutate(f["constraints"][0])
            self.assertEqual(normalize(f, contract()), f)

    def test_unchanged_canonical_and_unrelated_constraints(self):
        f = fixture()
        f["constraints"].append({"id":"OTHER","family":"unrelated","indices":["i in N"]})
        a = normalize(f, contract())
        self.assertEqual(a["constraints"][1], f["constraints"][1])
        self.assertEqual(normalize(a, contract()), a)

    def test_transport_hook_preserves_request_and_call_count(self):
        from hlrd_safe.experiments import baseline_agents as b
        f = fixture()
        prompt = json.dumps({"experiment_b_shared_contract": contract()})+"\nReturn JSON only"
        with patch.object(b, "complete_formulation_with_transport_recovery", return_value=f) as native:
            install()
            kw = {"user_prompt":prompt, "transport_label":"shared_baseline_initial"}
            a = b.complete_formulation_with_transport_recovery(**kw)
            native.assert_called_once_with(**kw)
            self.assertEqual(a["constraints"][0]["indices"], TARGET_SCOPE)
            self.assertEqual(b.complete_formulation_with_transport_recovery(
                user_prompt=prompt, transport_label="unrelated"), f)


if __name__ == "__main__":
    unittest.main()
