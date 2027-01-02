import json, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
import cab_m2_documents as d


class DocumentsTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.work = Path(self.t.name)
        self.run = self.work/"runs"/"cab10_m2_cab1_standard_test"
        self.run.mkdir(parents=True)
        self.put(self.run/"cab_binding.json",{})
        self.put(self.run/"run_result.json",{"status":"AWAITING_HITL","next_action":"await_hitl_review"})
        self.saved = self.run/"run_result.json"
        self.ident = {"system":"M2", "cab_binding_sha256":d.l.sha(self.run/"cab_binding.json")}
        self.patches = [patch.object(d.l,"WORK",self.work),
            patch.object(d.l,"checked_run",return_value=(self.run,self.ident))]
        for p in self.patches:p.start()
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        self.t.cleanup()
    def put(self,path,obj):
        path.write_text(json.dumps(obj))
    def finalized(self):
        self.put(self.saved,{"status":"PASS","next_action":"complete",
            "execution_status":"COMPLETED","experimental_outcome":"accepted_solution",
            "validated_feasible":True,"solution_validation_status":"PASS","objective_value":5.0})
    def report(self):
        folder=self.work/"reports"/(self.run.name+"_test")
        folder.mkdir(parents=True,exist_ok=True)
        pdf=folder/"FINAL_RUN_REPORT.pdf";pdf.write_bytes(b"%PDF-test")
        h=d.l.sha(pdf)
        self.put(folder/"REPORT_MANIFEST.json",{"run_id":self.run.name,"run_status":"PASS",
            "compilation":{"status":"COMPILED","pdf_sha256":h},
            "input_files":{"run_result.json":d.l.sha(self.saved)},
            "outputs":{pdf.name:h}})
        return pdf
    def test_approval_pdf_created_once(self):
        old=self.saved.read_bytes()
        v=self.work/"reviews"/"view"
        with patch.object(d.questionnaire,"find_view",side_effect=[None,v,v]),patch.object(d.l,"review") as create:
            self.assertEqual(d.ensure(self.run)["document"],str(v/"COMPLETE_DOSSIER.pdf"))
            d.ensure(self.run);create.assert_called_once()
        self.assertEqual(self.saved.read_bytes(),old)
    def test_guidance_not_approval(self):
        self.put(self.saved,{"status":"AWAITING_HITL","next_action":"await_human_repair_feedback"})
        with patch.object(d.questionnaire,"find_view",return_value=self.work/"guide") as find:
            self.assertEqual(d.ensure(self.run)["status"],"GUIDANCE_ONLY")
            find.assert_called_once_with(self.run,"feedback")
    def test_completed_report_reused_and_stale_rejected(self):
        self.finalized(); pdf=self.report()
        with patch.object(d.final_report,"generate") as gen:
            self.assertEqual(d.ensure(self.run)["document"],str(pdf))
            gen.assert_not_called()
        pdf.write_bytes(b"wrong")
        self.assertIsNone(d.valid_final_report(self.run))
    def test_missing_pdf_generated_without_solver(self):
        self.finalized()
        old=self.saved.read_bytes()
        with patch.object(d.final_report,"generate",side_effect=lambda *a,**k:self.report()) as gen:
            self.assertEqual(d.ensure(self.run)["status"],"FINAL_REPORT_READY")
            gen.assert_called_once()
        self.assertEqual(self.saved.read_bytes(),old)
    def test_infrastructure_failure_is_not_final(self):
        self.put(self.saved,{"status":"FAIL","next_action":None,"execution_status":"FAILED"})
        with patch.object(d.final_report,"generate") as gen:
            self.assertEqual(d.ensure(self.run)["status"],"NO_FINAL_DOCUMENT_YET")
            gen.assert_not_called()
    def test_reporting_error_preserves_outcome(self):
        self.finalized(); old=self.saved.read_bytes()
        with patch.object(d.l,"execute",return_value={"status":"PASS"}) as original:
            with patch.object(d,"ensure",side_effect=OSError("TeX unavailable")):
                with d.automatic(final=True):
                    with self.assertRaises(ValueError):d.l.execute(self.run,self.ident)
                self.assertIs(d.l.execute,original)
        self.assertEqual(self.saved.read_bytes(),old)


if __name__=="__main__":unittest.main()
