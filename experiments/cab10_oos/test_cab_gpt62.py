import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import cab_gpt62 as g
import prepare as p


class GPT62Tests(unittest.TestCase):
    def template(self):
        return {"model_name":g.ORIGINAL_MODEL, "provider_base_url":g.ENDPOINT,
                "metadata":{"reasoning_effort":"medium","provider_transport_capabilities":{"no_schema_json_transport":"plain_text_json"}},
                "temperature":None, "repair_budget":{"formulation_repairs":2},
                "solver_config":{"TimeLimit":600}}

    def test_only_model_changes(self):
        source=self.template()
        baseline=copy.deepcopy(source)
        with patch.object(g,"ORIGINAL_ADAPT",side_effect=lambda *a:copy.deepcopy(source)):
            new=g.adapt(None,None,None,None,None)
        self.assertEqual(source,baseline)
        expected=copy.deepcopy(baseline);expected["model_name"]=g.MODEL
        self.assertEqual(new,expected)

    def test_wrong_model_is_rejected(self):
        source=self.template()
        source["model_name"]="gpt-6.1-terra"
        with patch.object(g,"ORIGINAL_ADAPT",return_value=source):
            with self.assertRaises(ValueError):
                g.adapt(None,None,None,None,None)

    def test_wrong_reasoning_is_rejected(self):
        source=self.template()
        source["metadata"]["reasoning_effort"]="high"
        with patch.object(g,"ORIGINAL_ADAPT",return_value=source):
            with self.assertRaises(ValueError):
                g.adapt(None,None,None,None,None)

    def test_wrong_endpoint_is_rejected(self):
        source=self.template()
        source["provider_base_url"]="https://other.example/v1"
        with patch.object(g,"ORIGINAL_ADAPT",return_value=source):
            with self.assertRaises(ValueError):
                g.adapt(None,None,None,None,None)

    def test_cli_arguments_are_restored(self):
        before=sys.argv
        self.assertEqual(g.call_cli(lambda:sys.argv[1:],["test","--one"]),["test","--one"])
        self.assertIs(sys.argv,before)

    def test_probe_requests_strict_schema_without_provider(self):
        from types import SimpleNamespace
        from unittest.mock import MagicMock
        client=MagicMock()
        client.responses.stream.return_value.__enter__.return_value.get_final_response.return_value=SimpleNamespace(
            status="completed", output_text='{"status":"ok"}')
        with patch.dict(sys.modules, {"openai":SimpleNamespace(OpenAI=MagicMock(return_value=client))}), patch.dict("os.environ",{"OPENAI_API_KEY":"mock-key"}):
            self.assertEqual(g.probe(),0)
        request=client.responses.stream.call_args.kwargs
        self.assertEqual(request["model"],g.MODEL)
        self.assertEqual(request["reasoning"],{"effort":"medium"})
        self.assertEqual(request["text"]["format"]["type"],"json_schema")
        self.assertIs(request["text"]["format"]["strict"],True)

    def test_isolated_context_does_not_change_original_launcher(self):
        import cab_reviewer as c
        previous=(c.l.WORK,p.adapt,c.adapt,c.integration_hashes,c.l.call)
        base_hashes=c.integration_hashes()
        with g.isolated() as other:
            self.assertIs(other,c)
            self.assertEqual(c.l.WORK,g.WORK)
            self.assertNotEqual(c.l.WORK,previous[0])
            self.assertEqual(c.l.WORK.parent,previous[0])
            self.assertIs(p.adapt,g.adapt)
            self.assertIs(c.adapt,g.adapt)
            self.assertEqual({n:c.integration_hashes()[n] for n in base_hashes},base_hashes)
            self.assertIn("cab_gpt62.py",c.integration_hashes())
            self.assertIn("cab_campaign.py",c.integration_hashes())
            self.assertIn("cab_recovery.py",c.integration_hashes())
        self.assertEqual((c.l.WORK,p.adapt,c.adapt,c.integration_hashes,c.l.call),previous)
        self.assertEqual(c.integration_hashes(),base_hashes)


if __name__ == "__main__":
    unittest.main()
