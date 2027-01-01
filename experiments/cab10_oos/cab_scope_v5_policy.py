"""CAB-only reuse of archived S4 and existing reviewer96 validator corrections."""
from pathlib import Path
import copy, hashlib, importlib.abc, importlib.util, json, re, shutil, sys, tempfile, zipfile

ROOT = Path(__file__).resolve().parents[2]
S4_PATH = "src/hlrd_safe/verification/semantic_category_checker.py"
S4_SHA = "2a9faa410f3a90900cfb5cb6e726abfcb291adf7dfa511e04dd4a44bb1545924"
OLD = "If the strict disrupted model is infeasible, recovery is permitted."
NEW = ("Use the relaxed multi-vehicle access policy from the outset "
       "(primary_access_policy=recovery). The grounded scenario-conditioned access "
       "pool is authoritative; do not formulate a strict-first problem or invoke "
       "another recovery stage. Keep all other constraints unchanged.")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def clarify_draft(draft):
    if draft["scenario"] == "standard":
        return draft
    require(draft["scenario"] in ("hub_failure", "route_blockage") and
            draft["primary_access_policy"] == "recovery" and draft["recovery_allowed"] is False,
            "Unexpected disrupted access policy")
    require(draft["prompt"].count(OLD) == 1, "Unknown inherited recovery prompt")
    return dict(draft, prompt=draft["prompt"].replace(OLD, NEW))

def source_overrides(engine, system, root=ROOT):
    if system not in ("M1", "M2"):
        return {}
    sys.path.insert(0, str(root))
    try:
        from reviewer96 import engine_overlay
    finally:
        sys.path.remove(str(root))
    files = ["src/hlrd_safe/coding/codegen_validator.py",
             "src/hlrd_safe/coding/code_repair_agent.py"]
    if system == "M2":
        files.append("src/hlrd_safe/formulation/representation_normalizer.py")
    with tempfile.TemporaryDirectory() as d:
        stage = Path(d)
        for rel in files:
            target = stage / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(engine / rel, target)
        records, added = engine_overlay.apply(stage, system)
        expected = set(files) | {engine_overlay.PROOF_PATH}
        require({r["path"] for r in records} == expected and added == [engine_overlay.PROOF_PATH],
                "Unexpected existing reviewer overlay scope")
        result = {rel: (stage / rel).read_bytes() for rel in expected}
    if system == "M1":
        with zipfile.ZipFile(root / "artifacts/published-evidence.zip") as z:
            source = z.read("objects/" + S4_SHA)
        require(hashlib.sha256(source).hexdigest() == S4_SHA, "S4 source identity mismatch")
        # Reject a different historical input, even if the donor is intact.
        original = (engine / S4_PATH).read_text()
        import difflib
        change = list(difflib.ndiff(original.splitlines(), source.decode().splitlines()))
        require(not any(x.startswith("- ") for x in change) and
                sum(x.startswith("+ ") for x in change) == 7 and
                "rather than an invented Big-M" in source.decode(),
                "Unexpected S4 source delta")
        result[S4_PATH] = source
    return result

class _Sources(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self, engine, sources):
        self.sources = {p[4:-3].replace("/", "."): (str(engine / p), b)
                        for p, b in sources.items()}
    def find_spec(self, fullname, path=None, target=None):
        if fullname in self.sources:
            spec = importlib.util.spec_from_loader(fullname, self, origin=self.sources[fullname][0])
            spec.has_location = True
            return spec
    def create_module(self, spec):
        return None
    def exec_module(self, module):
        path, source = self.sources[module.__name__]
        exec(compile(source, path, "exec"), module.__dict__)

def install_sources(engine, system, root=ROOT):
    hook = _Sources(engine, source_overrides(engine, system, root))
    require(not set(hook.sources).intersection(sys.modules), "Install corrections before native imports")
    sys.meta_path.insert(0, hook)
    return hook

def _read_dict(path):
    try:
        obj = json.loads(path.read_text())
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}

def _repaired_evidence(case, run_dir, recovered):
    art = run_dir / "artifacts"
    # State and the complete final triplet remain authoritative.
    if recovered.get("state_path") or any((art / n).exists() for n in (
            "10_final_semantic_report.json", "11_final_structural_report.json",
            "12_final_verification_metrics.json")):
        return recovered
    for path in sorted(art.glob("12_metrics_after_repair_*.json"),
                       key=lambda p: int(p.stem.rsplit("_",1)[-1]) if p.stem.rsplit("_",1)[-1].isdigit() else -1,
                       reverse=True):
        suffix = path.stem.rsplit("_",1)[-1]
        if not suffix.isdigit():
            continue
        m = _read_dict(path)
        s = _read_dict(art / f"10_semantic_after_repair_{suffix}.json")
        t = _read_dict(art / f"11_structural_after_repair_{suffix}.json")
        if (not (art / f"09_repaired_formulation_{suffix}.json").is_file() or
            s.get("status") not in ("PASS", "FAIL") or t.get("status") not in ("PASS", "FAIL") or
            m.get("semantic_status") != s["status"] or m.get("structural_status") != t["status"] or
            not isinstance(m.get("official_atomic_cvr"), (int, float)) or
            not 0 <= m["official_atomic_cvr"] <= 100 or
            not isinstance(m.get("atomic_coverage_complete"), bool)):
            continue
        cvr, coverage, basis = case._recover_failure_cvr(metrics=m, initial_metrics={},
            initial_semantic={}, initial_structural={}, semantic=s, structural=t)
        ss = case._failed_formulation_atomic_check_ids(s)
        tt = case._failed_formulation_atomic_check_ids(t)
        return dict(recovered, semantic_status=s["status"], structural_status=t["status"],
                    cvr=cvr, coverage_complete=coverage, cvr_basis=basis,
                    formulation_repairs=max(int(suffix), recovered["formulation_repairs"]),
                    formulation_semantic_failed_check_ids=ss, formulation_structural_failed_check_ids=tt,
                    final_failed_check_ids=list(dict.fromkeys(ss+tt+recovered["codegen_active_failed_check_ids"])))
    return recovered

def _is_escalation(run_dir):
    candidate = run_dir / "artifacts/codegen/initial"
    m = _read_dict(candidate / "codegen_manifest.json")
    code = candidate / "generated_solver.py"
    return (m.get("status") == "GROUNDING_ESCALATION_REQUIRED" and
            m.get("artifacts_generated") is False and m.get("validation_status") == "NOT_RUN" and
            bool(m.get("reason")) and bool(m.get("required_action")) and
            code.is_file() and not code.read_text().strip())

def install_accounting(case):
    recover, classify = case.recover_partial_verification_evidence, case._classify_case_executor_failure
    def recovered(run_dir):
        result = _repaired_evidence(case, run_dir, recover(run_dir))
        result["cab_explicit_grounding_escalation"] = _is_escalation(run_dir)
        return result
    def classification(result):
        if (result.get("cab_explicit_grounding_escalation") and
            result.get("error") == "CodingAgentError: generated_solver_py must be a non-empty string." and
            result.get("semantic_status") == result.get("structural_status") == "PASS"):
            return "grounding_escalation_required"
        return classify(result)
    case.recover_partial_verification_evidence = recovered
    case._classify_case_executor_failure = classification
