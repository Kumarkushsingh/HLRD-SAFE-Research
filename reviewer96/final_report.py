"""Read-only final-run reporting. Never import generated code or invoke a solver."""
import ast
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import uuid
from . import launcher as l

VERSION = 'final_run_report_r8_1'
SECRET_KEYS = {'api_key', 'openai_api_key', 'authorization', 'password', 'wlssecret', 'wlsaccessid', 'access_token', 'provider_api_key'}


def decode(value):
    if isinstance(value, list):
        return [decode(x) for x in value]
    if not isinstance(value, dict):
        return value
    kind = value.get('__hlrd_transport_type__')
    if kind == 'mapping':
        return {decode(k): decode(v) for k, v in value['items']}
    if kind == 'tuple':
        return tuple(decode(x) for x in value['items'])
    if kind == 'set':
        return set(decode(x) for x in value['items'])
    if kind == 'string':
        return str(value.get('value', ''))
    return {k: decode(v) for k, v in value.items()}


def private_fields(value):
    """Redact credential-shaped fields in displayed records, never alter originals."""
    if isinstance(value, dict):
        return {str(k): ('[REDACTED]' if str(k).lower() in SECRET_KEYS else private_fields(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [private_fields(v) for v in value]
    return value


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def pair(key):
    if isinstance(key, (tuple, list)):
        return tuple(key)
    text = str(key)
    try:
        v = ast.literal_eval(text)
        if isinstance(v, (tuple, list)):
            return tuple(v)
    except (ValueError, SyntaxError):
        pass
    return tuple(x.strip() for x in text.split(','))


def normalized_id(value):
    return str(value)


def mapping(value):
    return {normalized_id(k): v for k, v in (value or {}).items()}


def compute_decisions(solution, context, nodes):
    """Reconstruct objective and assignments; incomplete inputs never imply zero."""
    issues = []
    hubs = [str(x) for x in solution.get('selected_hubs', [])]
    selected = solution.get('selected_access_routes')
    allocations = solution.get('vehicle_assignments')
    if allocations is None and isinstance(solution.get('vehicle_counts'), dict):
        allocations = []
        for key, count in solution['vehicle_counts'].items():
            keys = pair(key)
            if len(keys) != 2:
                issues.append('Invalid vehicle-count key: ' + str(key))
                continue
            allocations.append({'vehicle': keys[0], 'route': keys[1], 'count': count})
    costs = mapping(context.get('c_rho'))
    vehicle_costs = {tuple(str(x) for x in pair(k)): v for k, v in (context.get('c_v_pi') or {}).items()}
    members = mapping(context.get('route_members'))
    route_hubs = {}
    for hub, routes in (context.get('P_k') or {}).items():
        for route in routes:
            route_hubs.setdefault(str(route), set()).add(str(hub))
    access_meta = context.get('access_routes') or {}
    if isinstance(access_meta, list):
        access_meta = {str(r.get('id')): r for r in access_meta}
    access_meta = mapping(access_meta)
    node_names = {str(k): str(v.get('name', k)) for k, v in nodes.items() if isinstance(v, dict)}
    label = lambda n: node_names.get(str(n), str(n))
    access_rows = []
    access_complete = isinstance(selected, list) and 'c_rho' in context
    choices = {str(n): set() for n in context.get('N', [])}
    for hub in hubs:
        choices.setdefault(hub, set()).add(hub)
    if isinstance(selected, list) and len(set(selected)) != len(selected):
        issues.append('Repeated selected access-route IDs')
        access_complete = False
    for route in selected or []:
        route = str(route)
        coefficient = costs.get(route)
        if not number(coefficient):
            access_complete = False
            issues.append('Missing access coefficient: ' + route)
            coefficient = None
        candidates = route_hubs.get(route, set())
        hub = next(iter(candidates)) if len(candidates) == 1 else None
        covered = members.get(route)
        if hub is None or not isinstance(covered, (list, tuple, set)):
            issues.append('Unavailable route-to-hub/member mapping: ' + route)
        else:
            for node in covered:
                if str(node) != hub:
                    choices.setdefault(str(node), set()).add(hub)
        meta = access_meta.get(route) or {}
        access_rows.append({'route': route, 'hub': hub, 'hub_name': label(hub) if hub else None,
                            'nodes': [str(n) for n in covered] if covered is not None else None,
                            'vehicle': meta.get('vehicle'), 'cost': coefficient})
    vehicle_rows = []
    inter_complete = isinstance(allocations, list) and 'c_v_pi' in context
    totals = {}
    consolidated = {}
    for row in allocations or []:
        if not isinstance(row, dict):
            issues.append('Invalid vehicle allocation'); inter_complete = False; continue
        v, route, count = row.get('vehicle'), row.get('route'), row.get('count')
        if not number(count) or count < 0 or abs(count - round(count)) > 1e-5:
            issues.append('Invalid vehicle count'); inter_complete = False; continue
        if count == 0:
            continue
        key = (str(v), str(route))
        consolidated[key] = consolidated.get(key, 0) + count
    if isinstance(solution.get('vehicle_counts'), dict) and isinstance(allocations, list):
        alternative = {tuple(str(x) for x in pair(k)): v for k, v in solution['vehicle_counts'].items() if v != 0}
        if alternative != consolidated:
            issues.append('Vehicle-count exports disagree')
            inter_complete = False
    route_nodes = mapping(context.get('route_nodes'))
    for (v, route), count in sorted(consolidated.items()):
        c = vehicle_costs.get((v, route))
        subtotal = count * c if number(c) else None
        if subtotal is None:
            issues.append('Missing vehicle coefficient: ' + v + '/' + route)
            inter_complete = False
        else:
            totals[v] = totals.get(v, 0) + subtotal
        vehicle_rows.append({'vehicle': v, 'route': route, 'count': count, 'unit_cost': c,
                             'cost': subtotal, 'nodes': route_nodes.get(route)})
    access = sum(r['cost'] for r in access_rows) if access_complete else None
    inter = sum(r['cost'] for r in vehicle_rows) if inter_complete else None
    reconstructed = access + inter if access is not None and inter is not None else None
    recorded = solution.get('objective_value')
    checks = []
    if number(recorded) and reconstructed is not None:
        checks.append({'check': 'total = access + inter-hub', 'status': 'PASS' if math.isclose(recorded, reconstructed, rel_tol=1e-9, abs_tol=1e-5) else 'FAIL', 'recorded': recorded, 'recomputed': reconstructed})
    breakdown = solution.get('objective_breakdown') or {}
    for key, value in [('access_route_selection_cost', access), ('hub_route_vehicle_cost', inter)]:
        if number(breakdown.get(key)) and value is not None:
            checks.append({'check': key, 'status': 'PASS' if math.isclose(breakdown[key], value, rel_tol=1e-9, abs_tol=1e-5) else 'FAIL', 'recorded': breakdown[key], 'recomputed': value})
    recon_status = 'UNAVAILABLE' if reconstructed is None or not number(recorded) else ('FAIL' if issues or any(c['status'] == 'FAIL' for c in checks) else 'PASS')
    buckets = {}
    for display, keys in [('truck', ('truck',)), ('trailer', ('trailer',)), ('rail', ('freight_train', 'rail', 'train'))]:
        buckets[display] = sum(totals.get(k, 0) for k in keys) if inter_complete else None
    known = {'truck', 'trailer', 'freight_train', 'rail', 'train'}
    buckets['other'] = sum(v for k, v in totals.items() if k not in known) if inter_complete else None
    assignments = []
    for node, candidates in sorted(choices.items(), key=lambda x: (int(x[0]) if x[0].isdigit() else x[0])):
        hub = next(iter(candidates)) if len(candidates) == 1 else None
        assignments.append({'node': node, 'city': label(node), 'hub': hub, 'hub_city': label(hub) if hub else None,
                            'status': 'DERIVED_FROM_SELECTED_ROUTES' if hub in hubs else 'UNRESOLVED', 'candidate_hubs': sorted(candidates)})
    if not choices or any(r['status'] == 'UNRESOLVED' for r in assignments):
        issues.append('Some city assignments cannot be uniquely reconstructed')
    return {'selected_hubs': [{'id': h, 'name': label(h)} for h in hubs], 'assignments': assignments,
            'selected_access_routes': access_rows, 'vehicle_allocations': vehicle_rows,
            'costs': {'recorded_total': recorded, 'recomputed_total': reconstructed, 'access': access,
                      'inter_hub': inter, 'vehicle_types': totals if inter_complete else None, **buckets},
            'cost_reconciliation': {'status': recon_status, 'checks': checks}, 'issues': issues}


def failed_ids(record):
    if not isinstance(record, dict):
        return []
    found = set()
    for key in ('failed_checks', 'failed_check_ids', 'failed_categories', 'remaining_failed_checks'):
        for item in record.get(key) or []:
            if isinstance(item, str): found.add(item)
    for key in ('checks', 'categories'):
        for name, value in (record.get(key) or {}).items():
            if isinstance(value, dict) and value.get('status') == 'FAIL': found.add(str(name))
    return sorted(found)


def accepted_code_hash(result):
    validation = result.get('code_validation_status')
    # Older results can record execution without a separate validation status.
    if validation == 'PASS' or (validation is None and result.get('solver_executed') is True):
        return result.get('generated_solver_sha256')
    return None


def attempt_summary(result, history, reports, codes):
    """Recorded actions/outcomes, not inferred code changes or new validation."""
    rows = []
    available = {c['sha256'] for c in codes}
    final_hash = accepted_code_hash(result)
    formulation_repairs = history.get('formulation') or []
    initial_form = [r for r in reports if 'initial' in Path(r['path']).name.lower() and any(k in r['path'] for k in ('semantic', 'structural'))]
    if result.get('initial_semantic_status') is not None or result.get('initial_structural_status') is not None:
        initial_failed = sorted({k for r in initial_form for k in failed_ids(r['record'])})
        if not initial_failed and formulation_repairs and 'FAIL' in (result.get('initial_semantic_status'), result.get('initial_structural_status')):
            initial_failed = failed_ids(formulation_repairs[0].get('feedback') or formulation_repairs[0].get('verification_before_repair') or {})
        rows.append({'attempt': 'Formulation initial', 'failed_checks': initial_failed,
                     'action': 'Initial formulation verification', 'outcome': 'Semantic: ' + shown(result.get('initial_semantic_status')) + '; structural: ' + shown(result.get('initial_structural_status')),
                     'code_sha256': None, 'source_retained': None})
    for i, record in enumerate(formulation_repairs):
        if not isinstance(record, dict): continue
        feedback = record.get('feedback') or record.get('verification_before_repair') or {}
        rows.append({'attempt': ('Human' if record.get('human_feedback') else 'Automatic') + ' formulation repair ' + str(record.get('iteration', i + 1)),
                     'failed_checks': failed_ids(feedback), 'action': 'Recorded bounded formulation repair',
                     'outcome': ('Final semantic: ' + shown(result.get('final_semantic_status')) + '; structural: ' + shown(result.get('final_structural_status'))) if i == len(formulation_repairs) - 1 else 'Intermediate verification: see history',
                     'code_sha256': None, 'source_retained': None})
    code_repairs = history.get('code') or []
    gates = result.get('initial_codegen_gate_results') or {}
    if codes or gates or result.get('llm_codegen_attempted'):
        initial_code_reports = [r for r in reports if ('initial' in Path(r['path']).name.lower() and 'code' in Path(r['path']).name.lower()) or Path(r['path']).name.startswith('llm_proposal_')]
        initial_codes = [c for c in codes if 'initial' in Path(c['path']).parts or 'initial' in Path(c['path']).name.lower() or 'proposal' in Path(c['path']).name.lower()]
        initial_hash = initial_codes[0]['sha256'] if initial_codes else (final_hash if result.get('accepted_codegen_source') == 'llm_initial' else None)
        rows.append({'attempt': 'Code initial', 'failed_checks': sorted({k for r in initial_code_reports for k in failed_ids(r['record'])}),
                     'action': 'Initial code generation and checks', 'outcome': '; '.join(str(k) + ': ' + shown(v) for k, v in gates.items()) or 'See retained initial checks',
                     'code_sha256': initial_hash, 'source_retained': initial_hash in available if initial_hash else None})
    for i, record in enumerate(code_repairs):
        if not isinstance(record, dict): continue
        progress = record.get('repair_progress') or {}
        targeted = progress.get('targeted_failed_checks') or failed_ids(record.get('authoritative_classification') or {})
        resolved = progress.get('resolved_targeted_checks')
        identity = record.get('candidate_identity') or record.get('provider_candidate_identity') or {}
        code_hash = identity.get('generated_solver_sha256') or identity.get('candidate_file_sha256')
        status = record.get('status')
        rows.append({'attempt': 'Code repair ' + str(record.get('attempt_number', i + 1)),
                     'failed_checks': targeted, 'resolved_checks': resolved,
                     'remaining_checks': progress.get('remaining_targeted_checks'),
                     'action': 'LLM repair' + ('; ' + str(len(resolved)) + ' targeted checks resolved' if isinstance(resolved, list) else '; see recorded feedback'),
                     'outcome': shown(status).replace('_', ' ') + (' / executed' if code_hash == final_hash and result.get('solver_executed') else ''),
                     'recorded_outcome': status, 'code_sha256': code_hash,
                     'provider_code_sha256': (record.get('provider_candidate_identity') or {}).get('generated_solver_sha256'),
                     'source_retained': code_hash in available if code_hash else None})
    if final_hash:
        rows.append({'attempt': 'Final accepted code', 'failed_checks': [], 'action': 'Accepted candidate bound to final outcome',
                     'outcome': 'Executed' if result.get('solver_executed') else 'Accepted; execution not recorded',
                     'code_sha256': final_hash, 'source_retained': final_hash in available})
    return rows


def solver_metrics(result, security, spec):
    native = security.get('native_solver_attributes') or {}
    settings = spec.get('solver_config') or {}
    configured = settings.get('MIPGap')
    if configured is None: configured = settings.get('mip_gap')
    achieved = native.get('MIPGap')
    return {'workflow_runtime_seconds': result.get('runtime_seconds'),
            'native_solver_runtime_seconds': native.get('Runtime'),
            'achieved_mip_gap_percent': achieved * 100 if number(achieved) else None,
            'configured_mip_gap_tolerance_percent': configured * 100 if number(configured) else None}



class Reader:
    def __init__(self, run):
        self.run = Path(run).resolve()
        self.inventory = {}
        self.external_inventory = {}

    def bytes(self, path):
        path = Path(path)
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(self.run):
            raise ValueError('Missing, external or linked run artifact: ' + str(path))
        raw = path.read_bytes()
        self.inventory[path.relative_to(self.run).as_posix()] = hashlib.sha256(raw).hexdigest()
        return raw

    def json(self, path):
        return json.loads(self.bytes(path))

    def retained(self, value):
        """Rebase recorded absolute paths for copied evidence, never read outside run."""
        path = Path(str(value))
        if path.is_absolute() and path.is_relative_to(self.run):
            candidate = path
        elif self.run.name in path.parts:
            candidate = self.run.joinpath(*path.parts[path.parts.index(self.run.name) + 1:])
        elif not path.is_absolute():
            candidate = self.run / path
        else:
            return None
        if candidate.is_file() and not candidate.is_symlink() and candidate.resolve().is_relative_to(self.run):
            return candidate
        return None

    def external_json(self, path, root, expected):
        path = Path(path)
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(Path(root).resolve()):
            raise ValueError('External report evidence outside its allowed root')
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected: raise ValueError('External report evidence hash mismatch')
        self.external_inventory[str(path)] = expected
        return json.loads(raw)

    def verify(self):
        for name, digest in self.external_inventory.items():
            path = Path(name)
            if path.is_symlink() or l.sha(path) != digest: raise ValueError('External report evidence changed')
        for rel, digest in self.inventory.items():
            path = self.run / rel
            if path.is_symlink() or l.sha(path) != digest:
                raise ValueError('Run changed during report generation: ' + rel)


def collect(run):
    reader = Reader(run)
    ident = reader.json(reader.run / 'reviewer96_run.json')
    spec = reader.json(reader.run / 'run_spec.json')
    result = reader.json(reader.run / 'run_result.json')
    if result.get('status') not in ('PASS', 'FAIL'):
        raise ValueError('Final report requires a completed PASS/FAIL run')
    if ident.get('run_id') != reader.run.name or result.get('run_id') != reader.run.name or spec.get('run_id') != reader.run.name:
        raise ValueError('Run identities differ')
    if ident.get('spec_sha256') != reader.inventory['run_spec.json']:
        raise ValueError('Run spec differs from recorded identity')
    states = list((reader.run / 'state').glob('*.json'))
    if len(states) > 1:
        raise ValueError('Ambiguous final state')
    state = reader.json(states[0]) if states else {}
    solution = state.get('solution') or {}
    binding = ((result.get('terminal_stage_evidence') or {}).get('solver_execution') or {}).get('container_result_binding') or {}
    if not solution and binding.get('path'):
        path = reader.retained(binding['path'])
        if path:
            raw = reader.bytes(path)
            if hashlib.sha256(raw).hexdigest() != binding.get('sha256'):
                raise ValueError('Executed solution payload hash mismatch')
            solution = json.loads(raw).get('solution') or {}
    contexts = list((reader.run / 'artifacts').glob('container_execution/**/replay_input/solver_context.json'))
    execution = state.get('code_execution_report') or {}
    artifact_dir = ((execution.get('security_boundary') or {}).get('artifact_dir'))
    chosen = None
    if artifact_dir:
        chosen = reader.retained(str(artifact_dir) + '/replay_input/solver_context.json')
    if not chosen and binding.get('path'):
        payload = reader.retained(binding['path'])
        if payload:
            chosen = payload.parent.parent / 'replay_input/solver_context.json'
            if not chosen.is_file(): chosen = None
    if not chosen and contexts:
        # Never choose an arbitrary attempt when contexts differ.
        candidates = {hashlib.sha256(reader.bytes(p)).hexdigest(): p for p in contexts}
        if len(candidates) == 1: chosen = next(iter(candidates.values()))
    context = decode(reader.json(chosen)) if chosen else {}
    grounded = state.get('grounded_context') or {}
    if not grounded:
        for path in sorted((reader.run / 'artifacts').rglob('*.json')):
            if path.name == '02_strict_context.json' or 'verified_instance_context' in path.name:
                candidate = reader.json(path)
                if isinstance(candidate, dict) and isinstance(candidate.get('nodes'), dict):
                    grounded = candidate
                    break
    nodes = grounded.get('nodes') or {}
    final_formulation = state.get('formulation')
    if not final_formulation:
        candidates = sorted((reader.run / 'artifacts').glob('*formulation*.json'))
        for path in reversed(candidates):
            candidate = reader.json(path)
            if isinstance(candidate, dict) and 'objective' in candidate and isinstance(candidate.get('constraints'), list):
                final_formulation = candidate
                break
    decisions = compute_decisions(solution, context, nodes) if solution else None
    codes, reports = [], []
    accepted = accepted_code_hash(result)
    for path in sorted((reader.run / 'artifacts').rglob('*')):
        if not path.is_file(): continue
        if path.is_symlink(): raise ValueError('Linked artifact in report input')
        if path.suffix == '.py':
            raw = reader.bytes(path); digest = hashlib.sha256(raw).hexdigest()
            codes.append({'path': path.relative_to(reader.run).as_posix(), 'sha256': digest,
                          'role': ('EXECUTED_ACCEPTED_CANDIDATE' if result.get('solver_executed') else 'ACCEPTED_CANDIDATE') if accepted and digest == accepted else 'RETAINED_CANDIDATE_OR_HELPER',
                          'source': raw.decode('utf-8', errors='replace')})
        elif path.suffix == '.json' and any(t in path.name.lower() for t in ('validation', 'semantic', 'structural', 'metrics', 'repair_record', 'codegen_manifest', 'variable_constraint_map')):
            value = reader.json(path)
            reports.append({'path': path.relative_to(reader.run).as_posix(), 'sha256': reader.inventory[path.relative_to(reader.run).as_posix()], 'record': private_fields(value)})
    unavailable = []
    if not solution: unavailable.append('Numerical solution payload unavailable; costs, routes and assignments are not reconstructed.')
    if solution and not context: unavailable.append('Executed solver context unavailable; grounded cost and assignment reconstruction incomplete.')
    if not nodes: unavailable.append('City-name metadata unavailable; dataset IDs are retained.')
    if accepted and not any(c['sha256'] == accepted for c in codes):
        unavailable.append('Accepted generated code is not available among retained source files.')
    repair_history = {'formulation': state.get('repair_attempts') or [],
                      'code': state.get('code_repair_attempts') or result.get('code_repair_attempts') or (result.get('details') or {}).get('code_repair_history') or [],
                      'candidate_evidence': result.get('codegen_attempt_evidence') or [],
                      'repair_evidence': result.get('repair_attempt_evidence') or []}
    def referenced_sources(value):
        if isinstance(value, dict):
            for item in value.values(): yield from referenced_sources(item)
        elif isinstance(value, list):
            for item in value: yield from referenced_sources(item)
        elif isinstance(value, str) and value.endswith('.py') and reader.run.name in Path(value).parts:
            yield value
    for source in sorted(set(referenced_sources(repair_history))):
        if not reader.retained(source):
            unavailable.append('Referenced candidate source unavailable: ' + source)
    approvals = [state.get('hitl_decision')] if state.get('hitl_decision') else []
    for path in sorted((reader.run / 'questionnaire_records').glob('*.json')):
        receipt = reader.json(path)
        # Receipts bind review artifacts outside run; leave original dossier untouched.
        approvals.append({'saved_input_receipt': receipt})
    security = execution.get('security_boundary') or (result.get('details') or {}).get('execution_security_boundary') or {}
    active = reader.json(reader.run / 'active_qualification.json') if (reader.run / 'active_qualification.json').is_file() else None
    for receipt_record in list(approvals):
        receipt = receipt_record.get('saved_input_receipt') if isinstance(receipt_record, dict) else None
        if not receipt: continue
        path = Path(receipt.get('file') or '')
        review_root = (l.WORK / 'reviews').resolve()
        if not path.is_file() and receipt.get('file_sha256'):
            matches = [p for p in review_root.rglob(path.name) if p.is_file() and not p.is_symlink() and l.sha(p) == receipt['file_sha256']]
            if matches: path = matches[0]
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(review_root):
            unavailable.append('Saved earlier human decision file is unavailable; its bound receipt is retained.')
            continue
        decision = reader.external_json(path, review_root, receipt.get('file_sha256'))
        approvals.append({'decision': private_fields(decision), 'decision_sha256': receipt['file_sha256']})
    qualification_history = [reader.json(path) for path in sorted((reader.run / 'qualification_bindings').glob('*.json'))]
    recovery_receipts = [reader.json(path) for path in sorted(reader.run.glob('recovery_*.json'))]
    qualification_packages = None
    qbinding = (active or {}).get('qualification') or {'path': ident.get('qualification'), 'sha256': ident.get('qualification_sha256')}
    qpath = Path(qbinding.get('path') or '')
    if not qpath.is_file() and qbinding.get('sha256'):
        matches = [p for p in (l.WORK / 'qualifications').rglob('backend_qualification.json') if not p.is_symlink() and l.sha(p) == qbinding['sha256']]
        if matches: qpath = matches[0]
    if qpath.is_file() and not qpath.is_symlink() and qpath.resolve().is_relative_to((l.WORK / 'qualifications').resolve()):
        qualified = reader.external_json(qpath, l.WORK / 'qualifications', qbinding.get('sha256'))
        qualification_packages = (qualified.get('binding') or {}).get('packages')
    profile = (spec.get('instance') or {}).get('instance_id') or grounded.get('instance_profile_id')
    controls = grounded.get('control_parameters') or spec.get('instance') or {}
    data = {'version': VERSION, 'run_id': reader.run.name, 'system': ident.get('system'),
            'profile': profile, 'scenario': spec.get('scenario'), 'controls': {k: controls.get(k) for k in ('W', 'T_a', 'T_h', 'p')},
            'request': spec.get('prompt'), 'scenario_payload': spec.get('scenario_payload'),
            'status': result.get('status'), 'validated_feasible': result.get('validated_feasible'),
            'failure_classification': result.get('failure_classification'), 'error': result.get('error'),
            'model': spec.get('model_name'), 'provider_endpoint': spec.get('provider_base_url'),
            'validation': {k: result.get(k) for k in ('final_semantic_status', 'final_structural_status', 'code_validation_status', 'solution_validation_status', 'final_failed_check_ids')},
            'solver': {'host_packages_from_qualification': qualification_packages, 'recorded_status': result.get('solver_status'), 'configured_limits': spec.get('solver_config'),
                       'native_attributes': security.get('native_solver_attributes'), 'execution_profile': security.get('execution_profile'),
                       'worker_image_id': security.get('image_id'), 'internal_qualification_sha256': security.get('qualification_sha256'),
                       **solver_metrics(result, security, spec), 'note': 'Solver status and gap are reported as recorded. OPTIMAL is subject to configured tolerances; no new optimality proof is performed.'},
            'decisions': decisions, 'repair_budget': spec.get('repair_budget'),
            'repair_counts': {k: result.get(k) for k in ('formulation_repairs', 'human_guided_formulation_repairs', 'code_repairs')},
            'attempt_summary': private_fields(attempt_summary(result, repair_history, reports, codes)),
            'repair_history': private_fields(repair_history), 'human_review': private_fields(approvals),
            'recorded_errors': private_fields(state.get('errors') or (result.get('details') or {}).get('errors') or []),
            'final_formulation': private_fields(final_formulation), 'code_candidates': codes,
            'retained_reports': reports, 'unavailable': unavailable,
            'provenance': {'original_identity': ident, 'active_qualification': active, 'qualification_history': qualification_history, 'recovery_receipts': recovery_receipts, 'accepted_code_sha256': accepted,
                           'source_plan_sha256': ident.get('source_plan_sha256'), 'input_files': reader.inventory, 'external_input_files': reader.external_inventory},
            'resource_usage': private_fields({'recorded': result.get('resource_usage'), **{k: result.get(k) for k in ('input_tokens', 'output_tokens', 'total_tokens', 'runtime_seconds', 'codegen_attempt_count', 'provider_transport_attempt_count')}, 'usage_completeness': 'NOT_ESTABLISHED_BY_REPORT', 'interrupted_usage_note': 'Interrupted provider usage may be incomplete; unknown usage is not zero.' if active else None}),
            'scope': 'Presentation of a saved completed run; no provider call, candidate execution, solver run or new approval.',
            'included_in_published_results': ident.get('included_in_published_results', False)}
    reader.verify()
    return data, reader


def shown(value):
    if value is None: return 'N/A'
    if isinstance(value, (dict, list)): return json.dumps(value, ensure_ascii=True, default=str)
    if isinstance(value, float): return result_number(value)
    return str(value)


def result_number(value):
    if not number(value): return shown(value)
    text = format(value, '.1f')
    return '0.0' if text == '-0.0' else text


def exact_setting(value):
    """Keep technical settings exact when one decimal would change their value."""
    if number(value) and float(result_number(value)) != value:
        return str(value)
    return result_number(value) if number(value) else shown(value)


def tex(value):
    text = shown(value).encode('ascii', errors='backslashreplace').decode()
    escapes = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}', '<': r'\textless{}', '>': r'\textgreater{}'}
    parts = []
    streak = 0
    for c in text:
        parts.append(escapes.get(c, c))
        streak = streak + 1 if c.isalnum() else 0
        if c in '/_:' or streak >= 16:
            parts.append(r'\allowbreak{}')
            streak = 0
    return ''.join(parts)


def csv_file(path, rows, fields):
    with path.open('x', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); writer.writeheader()
        for row in rows:
            writer.writerow({k: (json.dumps(row.get(k), ensure_ascii=True) if isinstance(row.get(k), (list, dict)) else row.get(k)) for k in fields})


def compact_evidence(value):
    """PDF presentation only; complete records remain in FINAL_RUN_REPORT.json."""
    if isinstance(value, list):
        if len(value) > 40:
            raw = json.dumps(value, sort_keys=True, default=str).encode()
            return {'record_count': len(value), 'presentation': 'Repeated/large record list retained in full in FINAL_RUN_REPORT.json', 'sha256': hashlib.sha256(raw).hexdigest()}
        return [compact_evidence(v) for v in value]
    if isinstance(value, dict):
        if len(value) > 40:
            return {'record_count': len(value), 'presentation': 'Large mapping retained in full in FINAL_RUN_REPORT.json', 'first_ten_entries': {str(k): compact_evidence(v) for k, v in list(value.items())[:10]}}
        if isinstance(value.get('checks'), dict) and 'status' in value:
            checks = value['checks']
            return {**{k: compact_evidence(v) for k, v in value.items() if k != 'checks'},
                    'passed_check_ids': [k for k, v in checks.items() if isinstance(v, dict) and v.get('status') == 'PASS'],
                    'nonpassing_checks': {k: compact_evidence(v) for k, v in checks.items() if not isinstance(v, dict) or v.get('status') != 'PASS'}}
        return {k: compact_evidence(v) for k, v in value.items()}
    if isinstance(value, str) and len(value) > 12000:
        return {'characters': len(value), 'sha256': hashlib.sha256(value.encode()).hexdigest(), 'presentation': 'Long embedded payload retained in full in FINAL_RUN_REPORT.json; retained code files have separate PDF appendices.'}
    return value


def render_sources(data, output):
    decisions = data['decisions'] or {}
    costs = decisions.get('costs') or {}
    summary = {'Profile': data['profile'], **data['controls'], 'Total cost': costs.get('recorded_total'),
               'Access cost': costs.get('access'), 'Inter-hub cost': costs.get('inter_hub'),
               'Hubs': ','.join(h['id'] for h in decisions.get('selected_hubs', [])),
               'Truck cost': costs.get('truck'), 'Trailer cost': costs.get('trailer'), 'Rail cost': costs.get('rail'), 'Other vehicle cost': costs.get('other')}
    csv_file(output / 'summary.csv', [summary], list(summary))
    csv_file(output / 'assignments.csv', decisions.get('assignments', []), ['node', 'city', 'hub', 'hub_city', 'status'])
    csv_file(output / 'access_routes.csv', decisions.get('selected_access_routes', []), ['route', 'hub', 'hub_name', 'nodes', 'vehicle', 'cost'])
    csv_file(output / 'vehicle_allocations.csv', decisions.get('vehicle_allocations', []), ['route', 'vehicle', 'count', 'unit_cost', 'cost', 'nodes'])
    csv_file(output / 'attempt_summary.csv', data['attempt_summary'], ['attempt', 'failed_checks', 'action', 'outcome', 'code_sha256', 'source_retained', 'resolved_checks', 'remaining_checks'])
    csv_file(output / 'solver_details.csv', [{'field': k, 'value': v} for k, v in data['solver'].items()], ['field', 'value'])
    csv_file(output / 'code_index.csv', data['code_candidates'], ['path', 'sha256', 'role'])
    l.write_new(output / 'FINAL_RUN_REPORT.json', data)
    lines = [r'\documentclass[10pt]{article}', r'\usepackage[a4paper,margin=18mm]{geometry}',
             r'\usepackage[T1]{fontenc}', r'\usepackage{lmodern,longtable,booktabs,tabularx,fvextra,xcolor,hyperref}',
             r'\hypersetup{hidelinks}', r'\setlength{\parindent}{0pt}', r'\setlength{\parskip}{5pt}', r'\setlength{\emergencystretch}{3em}', r'\begin{document}',
             r'{\LARGE\bfseries HLRD-SAFE Final Run Report}\par', tex(data['run_id']),
             r'\textbf{Outcome: }' + tex(data['status']) + r'\quad \textbf{Validated feasible: }' + tex(data['validated_feasible']),
             tex(data['scope']), r'\tableofcontents\newpage']
    def section(title): lines.append(r'\section{' + tex(title) + '}')
    def table(headers, rows, widths=None):
        cols = widths or ('X' * len(headers))
        lines.extend([r'\par\noindent', r'\begin{tabularx}{\textwidth}{' + cols + '}', r'\toprule', ' & '.join(r'\textbf{' + tex(h) + '}' for h in headers) + r'\\\midrule'])
        for row in rows: lines.append(' & '.join(tex(x) for x in row) + r'\\')
        lines.extend([r'\bottomrule', r'\end{tabularx}', r'\par'])
    def literal(title, content):
        if title.startswith(('Evidence:', 'Code:')):
            section(('Evidence record ' if title.startswith('Evidence:') else 'Retained code ') + str(len(list(output.glob('appendix_*.txt')))))
            lines.append(tex(title) + r'\par')
        else:
            section(title)
        name = 'appendix_' + str(len(list(output.glob('appendix_*.txt')))).zfill(3) + '.txt'
        raw = content if isinstance(content, str) else json.dumps(compact_evidence(content), indent=2, ensure_ascii=True, default=str)
        (output / name).write_text(raw.encode('ascii', errors='backslashreplace').decode(), encoding='utf-8')
        lines.append(r'\VerbatimInput[breaklines=true,breakanywhere=true,fontsize=\scriptsize]{' + name + '}')
    section('Request and profile')
    table(['Field', 'Value'], [('System', data['system']), ('Profile / scenario', shown(data['profile']) + ' / ' + shown(data['scenario'])), *data['controls'].items(), ('Model', data['model']), ('Endpoint', data['provider_endpoint'])], 'lX')
    lines.append(tex(data['request']))
    section('Outcome and validation')
    table(['Measure', 'Recorded value'], [('Outcome', data['status']), ('Validated feasible', data['validated_feasible']), ('Failure classification', data['failure_classification']), *data['validation'].items()], 'lX')
    if data['error']: lines.append(tex(data['error']))
    for note in data['unavailable']: lines.append(r'\textbf{Unavailable evidence: }' + tex(note))
    section('Cost summary')
    table(['Component', 'Cost'], [(label, result_number(costs.get(key))) for label, key in [('Total recorded objective', 'recorded_total'), ('Total recomputed', 'recomputed_total'), ('Access routes', 'access'), ('Inter-hub vehicle subtotal', 'inter_hub'), ('Truck (within inter-hub)', 'truck'), ('Trailer (within inter-hub)', 'trailer'), ('Rail (within inter-hub)', 'rail'), ('Other vehicle types (within inter-hub)', 'other')]], 'Xr')
    lines.append('Vehicle-type costs partition the inter-hub subtotal. Do not add them to that subtotal again. Costs use recorded dataset units; no currency conversion is assumed.')
    lines.append('Cost reconciliation: ' + tex((decisions.get('cost_reconciliation') or {}).get('status')))
    for issue in decisions.get('issues', []): lines.append(tex(issue))
    section('Attempt summary')
    lines.append(tex('This table reports saved checks, actions and outcomes. Candidate hashes are not execution claims; only the final matching accepted hash is labelled executed. Source availability is recorded separately in attempt_summary.csv. Full feedback and code remain in the appendices and JSON.'))
    lines.extend([r'{\footnotesize', r'\begin{longtable}{p{0.11\textwidth}p{0.24\textwidth}p{0.15\textwidth}p{0.15\textwidth}p{0.17\textwidth}}', r'\toprule',
                  r'\textbf{Attempt} & \textbf{Failed / targeted checks} & \textbf{Repair action} & \textbf{Outcome} & \textbf{Code SHA-256}\\\midrule', r'\endhead'])
    for row in data['attempt_summary']:
        lines.append(' & '.join(tex(v) for v in (row['attempt'], '; '.join(row['failed_checks']) or 'None recorded', row['action'], row['outcome'], row['code_sha256'])) + r'\\')
    lines.extend([r'\bottomrule', r'\end{longtable}', '}'])
    section('Selected hubs and cities served')
    groups = {}
    for row in decisions.get('assignments', []): groups.setdefault((row['hub'], row['hub_city']), []).append(row['city'] + ' (' + row['node'] + ')')
    table(['Hub ID', 'Hub city', 'Cities served'], [(k[0], k[1], ', '.join(v)) for k, v in groups.items()])
    lines.append('Assignments are derived from selected access-route membership and hub endpoints, including each selected hub serving itself. Ambiguities remain unresolved.')
    section('Selected access routes')
    table(['Route', 'Hub', 'Nodes', 'Cost'], [(r['route'], r['hub'], r['nodes'], result_number(r['cost'])) for r in decisions.get('selected_access_routes', [])])
    section('Inter-hub routes and vehicle allocation')
    table(['Route / nodes', 'Vehicle', 'Count', 'Unit cost', 'Cost'], [(r['route'] + ' / ' + shown(r['nodes']), r['vehicle'], int(round(r['count'])), result_number(r['unit_cost']), result_number(r['cost'])) for r in decisions.get('vehicle_allocations', [])])
    section('Solver execution')
    lines.append(tex(data['solver']['note']))
    metrics = data['solver']
    pct = lambda key: result_number(metrics[key]) if number(metrics.get(key)) else None
    table(['Runtime or tolerance', 'Recorded value'], [
        ('Recorded workflow runtime (seconds)', metrics.get('workflow_runtime_seconds')),
        ('Native solver runtime (seconds)', metrics.get('native_solver_runtime_seconds')),
        ('Achieved MIP gap (percent)', pct('achieved_mip_gap_percent')),
        ('Configured MIP gap tolerance (percent)', exact_setting(metrics.get('configured_mip_gap_tolerance_percent')))], 'Xr')
    lines.append('Workflow runtime and native solver runtime are distinct recorded measures. The achieved solver MIP gap is not reference-objective deviation.')
    metric_keys = {'workflow_runtime_seconds', 'native_solver_runtime_seconds', 'achieved_mip_gap_percent', 'configured_mip_gap_tolerance_percent'}
    table(['Field', 'Value'], [(k, v) for k, v in metrics.items() if k not in metric_keys | {'native_attributes', 'note'}], 'lX')
    native_labels = {'Runtime': 'Runtime (native solver seconds)', 'MIPGap': 'MIP gap (percent)'}
    table(['Native solver attribute', 'Recorded value'], [(native_labels.get(k, k),
          result_number(100 * v) if k == 'MIPGap' and number(v) else
          exact_setting(v) if 'tol' in k.lower() else
          int(v) if k in {'Status', 'SolCount', 'NodeCount', 'IterCount', 'BarIterCount'} and number(v) and v == round(v) else v)
          for k, v in (metrics.get('native_attributes') or {}).items()], 'lX')
    section('Formulation and code history')
    table(['Count', 'Recorded value'], list(data['repair_counts'].items()), 'lX')
    lines.append('Every retained code file is indexed below. Only a matching accepted code hash plus recorded solver execution is labelled executed. Missing attempt sources are not reconstructed by an LLM.')
    table(['Source file', 'Role'], [(c['path'], c['role']) for c in data['code_candidates']])
    lines.append(tex('Appendices include full retained code. Repeated passing-check details and large nested record lists are summarized for readability; complete raw records remain in FINAL_RUN_REPORT.json.'))
    literal('Human decisions and questionnaire receipts', data['human_review'])
    literal('Recorded errors and failures', data['recorded_errors'])
    literal('Formulation repair history', data['repair_history']['formulation'])
    literal('Code repair history and feedback', {k: v for k, v in data['repair_history'].items() if k != 'formulation'})
    literal('Final formulation (saved machine-readable record)', data['final_formulation'])
    literal('Provenance, qualification bindings and input hashes', data['provenance'])
    literal('Recorded resource usage', data['resource_usage'])
    emitted_code = set()
    for c in data['code_candidates']:
        if c['sha256'] in emitted_code: continue
        emitted_code.add(c['sha256'])
        literal('Code: ' + c['path'], '# Role: ' + c['role'] + '\n# SHA-256: ' + c['sha256'] + '\n' + c['source'])
    emitted_reports = set()
    for r in data['retained_reports']:
        if r['sha256'] in emitted_reports: continue
        emitted_reports.add(r['sha256'])
        literal('Evidence: ' + r['path'], r['record'])
    lines.append(r'\end{document}')
    (output / 'FINAL_RUN_REPORT.tex').write_text('\n'.join(lines), encoding='utf-8')
    (output / 'README.md').write_text('# Final Run Report\n\n' + data['scope'] + '\n\nOpen FINAL_RUN_REPORT.pdf. Full-precision tables: summary.csv, assignments.csv, access_routes.csv, vehicle_allocations.csv. FINAL_RUN_REPORT.json includes code/history and input identities. Original review dossiers remain unchanged. Missing values are N/A, not zero.\n', encoding='utf-8')
    return summary


def compile_pdf(output, mode):
    args = ['pdflatex', '-output-format=pdf', '-no-shell-escape', '-interaction=nonstopmode', '-halt-on-error', 'FINAL_RUN_REPORT.tex']
    env = {k: v for k, v in os.environ.items() if k in ('PATH', 'SystemRoot', 'WINDIR', 'HOME', 'TEMP', 'TMP', 'TEXMF', 'TEXFORMATS', 'TEXFONTMAPS')}
    image = None
    if mode == 'docker':
        from .render import docker_tex_command
        image = subprocess.run(['docker', 'image', 'inspect', '--format', '{{.Id}}', l.PDF_IMAGE], check=True, capture_output=True, text=True, env=env).stdout.strip()
        if not image.startswith('sha256:'): raise ValueError('PDF renderer identity unavailable')
        args = docker_tex_command(args, output, image)
    elif mode != 'local':
        raise ValueError('Unknown PDF engine')
    logs = []
    # The first pass can grow the contents to several pages; a third pass
    # stabilizes the displayed page references after that pagination change.
    for _ in range(3):
        proc = subprocess.run(args, cwd=output, env=env, capture_output=True, text=True, timeout=180)
        logs.append(proc.stdout + proc.stderr)
        if proc.returncode: break
    (output / 'compile.log').write_text('\n'.join(logs), encoding='utf-8')
    pdf = output / 'FINAL_RUN_REPORT.pdf'
    if proc.returncode or not pdf.is_file() or not pdf.read_bytes().startswith(b'%PDF-'):
        return {'status': 'UNAVAILABLE', 'renderer_image_id': image, 'reason': 'See compile.log; JSON/CSV exports remain available.'}
    return {'status': 'COMPILED', 'renderer_image_id': image, 'pdf_sha256': l.sha(pdf)}


def generate(run, *, pdf_engine='docker', open_view=False, output_root=None):
    run, ident = l.checked_run(Path(run))
    data, reader = collect(run)
    output = Path(output_root or l.WORK / 'reports') / (run.name + '_' + uuid.uuid4().hex)
    output.mkdir(parents=True, exist_ok=False)
    summary = render_sources(data, output)
    try:
        compiled = compile_pdf(output, pdf_engine)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        compiled = {'status': 'UNAVAILABLE', 'reason': type(e).__name__ + ': ' + str(e)}
        if not (output / 'compile.log').exists():
            (output / 'compile.log').write_text(compiled['reason'], encoding='utf-8')
    reader.verify()
    result = {'status': 'FINAL_REPORT_CREATED', 'run_id': run.name, 'run_status': data['status'],
              'output_dir': str(output), 'pdf': str(output / 'FINAL_RUN_REPORT.pdf') if compiled['status'] == 'COMPILED' else None,
              'compilation': compiled, 'cost_reconciliation': ((data['decisions'] or {}).get('cost_reconciliation') or {}).get('status', 'UNAVAILABLE'),
              'input_files': dict(reader.inventory), 'outputs': {p.name: l.sha(p) for p in sorted(output.iterdir()) if p.is_file()},
              'provider_calls': 0, 'solver_runs': 0, 'original_run_modified': False}
    l.write_new(output / 'REPORT_MANIFEST.json', result)
    result = {k: v for k, v in result.items() if k not in ('input_files', 'outputs')}
    result['summary'] = summary
    result['manifest'] = str(output / 'REPORT_MANIFEST.json')
    if open_view and result['pdf']:
        from .questionnaire import open_pdf
        result['viewer'] = open_pdf(Path(result['pdf']))
    return result
