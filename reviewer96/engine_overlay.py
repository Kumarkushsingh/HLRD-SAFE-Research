"""Explicit prospective checker correction; original evidence remains frozen."""
import hashlib
from pathlib import Path

REVISION = 'route_copy_v1'
M2_ARC_SCOPE_REVISION = 'route_copy_arc_scope_v2'
M2_RENDER_REVISION = 'route_copy_arc_scope_domain_v3'
M2_REPAIR_REVISION = 'route_copy_arc_scope_domain_repair_v4'


def revision(system):
    return M2_REPAIR_REVISION if system == 'M2' else REVISION
PROOF_PATH = 'src/hlrd_safe/coding/route_arc_copy_proof.py'


def apply(root, system, *, include_arc_scope_alias=True, include_domain_reference=True, include_settings_repair=False):
    if system not in ('M1', 'M2'):
        return [], []
    root = Path(root)
    records = []

    def replace(rel, before, after, *, reason=None):
        path = root / rel
        old = path.read_bytes()
        text = old.decode()
        if text.count(before) != 1:
            raise ValueError('Unexpected archived source; checker overlay refused: ' + rel)
        new = text.replace(before, after).encode()
        path.write_bytes(new)
        records.append({'path': rel, 'original_sha256': hashlib.sha256(old).hexdigest(),
                        'working_sha256': hashlib.sha256(new).hexdigest(),
                        'reason': reason or 'Prospective bounded read-only route-arc dict-copy recognition, ' + REVISION})

    replace('src/hlrd_safe/coding/codegen_validator.py',
            '    reports = [_scenario_scope_grounding(tree, scope) for scope in scopes]',
            '    # Validation-only view: never changes generated executable code.\n'
            '    from hlrd_safe.coding.route_arc_copy_proof import expose_readonly_route_arc_copies\n'
            '    proven_tree = expose_readonly_route_arc_copies(tree)\n'
            '    if proven_tree is not tree:\n'
            '        tree = proven_tree\n'
            '        scopes = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)\n'
            '                  and n.name == "build_compact_hlrd_model"]\n'
            '    reports = [_scenario_scope_grounding(tree, scope) for scope in scopes]')
    # Keep the archived identifier as an explicit previous version for provenance.
    replace('src/hlrd_safe/coding/codegen_validator.py',
            '"validator_version": "verified_context_dataflow_v6",',
            '"validator_version": "verified_context_dataflow_v7_readonly_copy_54296",\n'
            '        "previous_validator_version": "verified_context_dataflow_v6",\n'
            '        "route_arc_copy_proof_version": "grounded_route_arc_dict_copy_54296_v1",')
    replace('src/hlrd_safe/coding/code_repair_agent.py',
            '"Direct exact-key indexing, a proven local alias, a transparent raising accessor, or a pure one-argument key-normalization wrapper over an exact lookup are acceptable; context.get(key, default) is not.",',
            '"Prefer route_arcs = context[\'route_arcs\'] or a proven fail-closed accessor with a direct alias. A shallow builtin dict copy, including a single-return helper, is accepted only when the bounded copy proof verifies its exact source, unshadowed builtins, read-only aliases and shared arc lists, and unobserved outer identity. Unsupported wrappers remain rejected; use direct access rather than repeatedly renaming the same wrapper. context.get(key, default) is forbidden.",')
    if system == 'M2' and include_arc_scope_alias:
        rel = 'src/hlrd_safe/formulation/representation_normalizer.py'
        replace(rel,
                '    token = _compact_words(str(value or "").replace("∈", " in "))',
                '    # Exact public A(pi) alias; the surrounding ID/family/helper/relation\n'
                '    # and scope proof gates remain mandatory. No missing domain is inferred.\n'
                '    binding = parse_outer_index_binding(value)\n'
                '    if (binding is not None\n'
                '            and re.fullmatch(r"\\(\\s*a\\s*,\\s*b\\s*\\)", binding.binder)\n'
                '            and re.fullmatch(r"A\\(\\s*pi\\s*\\)", binding.domain)):\n'
                '        return True\n'
                '    token = _compact_words(str(value or "").replace("∈", " in "))')
        replace(rel,
                '"hlrd_safe_public_representation_normalization_v17"',
                '"hlrd_safe_public_representation_normalization_v18_arc_scope_alias"')
        for record in records:
            if record['path'] == rel:
                record['reason'] = ('Prospective exact A(pi) condition-alias recognition; '
                                    'all mathematical proof gates retained, ' + M2_ARC_SCOPE_REVISION)

    if system == 'M2' and include_arc_scope_alias and include_domain_reference:
        reason = ('Prospective variable-domain reference recognition and rendering repair guidance, '
                  + M2_RENDER_REVISION)
        rel = 'src/hlrd_safe/formulation/domain_declaration_proof.py'
        replace(rel,
                'VERSION = "hlrd_safe_domain_reference_proof_54281_v1"',
                'VERSION = "hlrd_safe_domain_reference_proof_v2_variable_declarations"',
                reason=reason)
        replace(rel,
                '_TARGET = rf"(?:{_TARGET}|variables\\s*/\\s*domains\\s+metadata)"',
                '_TARGET = rf"(?:{_TARGET}|variables\\s*/\\s*domains\\s+metadata|variable\\s+declarations?)"',
                reason=reason)
        rel = 'scripts/run_three_configuration_case.py'
        replace(rel,
                '                repair_dossier_text = (',
                '                domain_declaration_blocked = any(\n'
                '                    isinstance(item, dict) and item.get("type") == "invalid_variable_domain_declaration"\n'
                '                    for item in human_result.errors\n'
                '                )\n'
                '                domain_guidance = (\n'
                '                    "For the flagged variable-domain declaration, verify the structured variables "\n'
                '                    "and domains against the public contract. If they already agree, use the raw "\n'
                '                    "declaration: Domains are declared in the variables and domains metadata. "\n'
                '                    "Preserve the domains, index order, and all mathematical relations."\n'
                '                    if domain_declaration_blocked else ""\n'
                '                )\n'
                '                domain_guidance_paragraph = domain_guidance + "\\n\\n" if domain_guidance else ""\n'
                '                repair_dossier_text = (',
                reason=reason)
        replace(rel,
                '                    f"{error_lines}\\n\\n"',
                '                    f"{error_lines}\\n\\n"\n'
                '                    f"{domain_guidance_paragraph}"',
                reason=reason)
        replace(rel,
                '                                "explicit approved domain."',
                '                                "explicit approved domain." if not domain_declaration_blocked else\n'
                '                                "The deterministic renderer rejected the variable-domain declaration. "\n'
                '                                "See the dossier for all flagged items."',
                reason=reason)
        replace(rel,
                '                                "public domain without changing the relation."',
                '                                "public domain without changing the relation." if not domain_declaration_blocked else\n'
                '                                domain_guidance + " Address other flagged items as listed in the dossier."',
                reason=reason)

    if system == 'M2' and include_settings_repair:
        replace('src/hlrd_safe/coding/code_repair_agent.py',
                '    payload = {\n'
                '        "required_formulation_id_contract": {',
                '    settings_guidance = _capacity_settings_repair(diagnostics)\n'
                '    payload = {\n'
                '        **({"capacity_settings_repair": settings_guidance} if settings_guidance else {}),\n'
                '        "required_formulation_id_contract": {',
                reason='Targeted M2 repair guidance for a pre-model solver settings dependency, '
                       + M2_REPAIR_REVISION)
        path = Path(__file__).parent / 'overlays' / 'capacity_settings_repair.py'
        anchor = 'def build_code_repair_user_prompt(request: CodeRepairRequest) -> str:'
        replace('src/hlrd_safe/coding/code_repair_agent.py', anchor,
                path.read_text(encoding='utf-8').rstrip() + '\n\n\n' + anchor,
                reason='Diagnose the settings merge from the recorded capacity proof failure, '
                       + M2_REPAIR_REVISION)

    proof = Path(__file__).parent / 'overlays/route_arc_copy_proof.py'
    target = root / PROOF_PATH
    if target.exists():
        raise ValueError('Unexpected route-copy proof already present in archived engine')
    target.write_bytes(proof.read_bytes())
    records.append({'path': PROOF_PATH, 'original_sha256': None,
                    'working_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                    'reason': 'New bounded validation-only proof, ' + REVISION})
    return records, [PROOF_PATH]
