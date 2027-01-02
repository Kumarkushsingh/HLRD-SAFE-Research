import ast,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from cab_precision_native import install,PRECISION
from cab_precision_policy import runner_source,REL
import cab_gpt62_continue_v6 as v6

class PrecisionTests(unittest.TestCase):
    def test_fixed_policy_and_rejection(self):
        original=lambda settings: dict(settings) if set(settings)=={"TimeLimit","MIPGap","Threads","OutputFlag"} else (_ for _ in ()).throw(ValueError("invalid"))
        worker=SimpleNamespace(validate_settings=original)
        config={"TimeLimit":600,"MIPGap":.01,"Threads":4,"OutputFlag":0}
        self.assertIs(install(worker),original)
        self.assertEqual(worker.validate_settings(config),{**config,**PRECISION})
        self.assertNotIn("FeasibilityTol",config)
        with self.assertRaises(ValueError):
            worker.validate_settings({**config,"FeasibilityTol":.1})
    def test_exact_runner_overlays(self):
        import cab_gpt62_scope_v6 as scope
        with scope.isolated() as c:
            for system in ("M1","M2"):
                engine=c.l.engine(system)
                if not engine.exists():c.l.restore(system)
                original=(engine/REL).read_text()
                changed=runner_source(engine,system).decode()
                ast.parse(changed)
                self.assertIn("cab_precision_native.py",changed)
                self.assertIn("cab_trusted_solver_precision",changed)
                self.assertIn("str(guard_path)",changed) if system=="M2" else self.assertNotIn("str(guard_path)",changed)
                self.assertEqual((engine/REL).read_text(),original)
    def test_native_process_preserves_m2_guard_and_effective_settings(self):
        launcher=Path(__file__).resolve().with_name("cab_precision_native.py")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            mod=root/"hlrd_safe/security"
            mod.mkdir(parents=True)
            (mod/"named_native_worker.py").write_text(
                "import json,sys\nfrom pathlib import Path\n"
                "def validate_settings(s):\n"
                "    if set(s)!= {'TimeLimit','MIPGap','Threads','OutputFlag'}: raise ValueError('invalid')\n"
                "    return s\n"
                "def main():\n"
                "    out=Path(sys.argv[3]); out.write_text(json.dumps({'observed':validate_settings(json.loads(Path(sys.argv[2]).read_text())), 'guard':json.loads(Path(sys.argv[4]).read_text())})); return 0\n")
            config={"TimeLimit":600,"MIPGap":.01,"Threads":4,"OutputFlag":0}
            (root/"settings.json").write_text(json.dumps(config))
            (root/"guard.json").write_text(json.dumps({"qualification_only":False,"authority":"unchanged"}))
            subprocess.run([sys.executable,"-I",str(launcher),str(root),str(root/"model.json"),
                            str(root/"settings.json"),str(root/"out.json"),str(root/"guard.json")],check=True)
            output=json.loads((root/"out.json").read_text())
            self.assertEqual(output["observed"],{**config,**PRECISION})
            self.assertEqual(output["guard"],{"qualification_only":False,"authority":"unchanged"})
            self.assertEqual(output["cab_trusted_solver_precision"],PRECISION)
    def test_retention_and_first_cell(self):
        from cab_campaign import cells
        rows=[dict(system=s,profile=p,scenario=t,state="PENDING",run_id=None,attempts=0,incidents=0)
              for s,p,t in cells("M1")]
        retain={(r["profile"],r["scenario"]):dict(r,state="FINALIZED",validated_feasible=True)
                for r in rows if (r["profile"],r["scenario"]) in v6.KEYS}
        merged=v6.merge_rows(rows,retain)
        self.assertEqual(sum(r["state"]=="FINALIZED" for r in merged),41)
        first=next(r for r in merged if r["state"]=="PENDING")
        self.assertEqual((first["profile"],first["scenario"]),("CAB6","route_blockage"))
        rows[0]["state"]="FINALIZED"
        with self.assertRaises(ValueError):v6.merge_rows(rows,retain)

if __name__=="__main__":unittest.main()
