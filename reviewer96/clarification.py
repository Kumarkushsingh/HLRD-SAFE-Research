"""Bound problem clarification through the preserved M2 runner; never an approval."""
import copy
import datetime as dt
import json
import math
import re
import sys
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid
from . import launcher as l
from .continuation import counts, internal

ACTION = 'await_human_clarification'
MANIFEST = 'CLARIFICATION_MANIFEST.json'
IMMUTABLE = {'ORIGINAL_CLARIFICATION_TEMPLATE.json', 'ORIGINAL_CLARIFICATION_DOSSIER.md',
             'CURRENT_PIR.json', 'REQUEST.json', 'COMPATIBILITY_REPORT.json', 'CLARIFICATION.md'}


def paused(run, ident):
    state = l.current_state(run)
    result = l.read(run / 'run_result.json')
    if (ident['system'] != 'M2' or state.get('status') != 'paused' or state.get('next_action') != ACTION
            or result.get('status') != 'AWAITING_HITL' or result.get('next_action') != ACTION
            or state.get('run_id') != run.name or result.get('run_id') != run.name):
        raise ValueError('Run is not at the active M2 clarification pause')
    if state.get('approved_formulation_path') or state.get('solver_executed') or state.get('codegen_bundle'):
        raise ValueError('Clarification cannot reset an approved or executed candidate')
    return state, result


def verify_bundle(view, run, state):
    view = Path(view)
    if view.is_symlink():
        raise ValueError('Linked clarification presentation')
    view = view.resolve()
    if (l.WORK / 'reviews').resolve() not in view.parents:
        raise ValueError('Clarification presentation is outside the review folder')
    manifest = l.read(view / MANIFEST)
    if manifest.get('status') != 'CLARIFICATION_ONLY' or manifest.get('run_id') != run.name:
        raise ValueError('Wrong clarification presentation')
    state_path = next((run / 'state').glob('*.json'))
    expected = {'state_sha256': l.sha(state_path), 'pir_sha256': l.stable(state.get('pir') or {}),
                'spec_sha256': l.sha(run / 'run_spec.json'), 'result_sha256': l.sha(run / 'run_result.json'),
                'repair_counts': counts(state)}
    if any(manifest.get(k) != v for k, v in expected.items()):
        raise ValueError('Clarification presentation is stale')
    files = manifest.get('immutable_outputs')
    if not isinstance(files, dict) or not IMMUTABLE.issubset(files):
        raise ValueError('Incomplete clarification inventory')
    for name, expected_hash in files.items():
        if not isinstance(name, str) or not name or any(c in name for c in '/\\:') or name in ('.', '..'):
            raise ValueError('Unsafe clarification inventory path')
        path = view / name
        if path.is_symlink() or not path.is_file() or l.sha(path) != expected_hash:
            raise ValueError('Clarification evidence changed')
    return manifest


def prepare(a):
    run, ident = l.checked_run(a.run_dir)
    state, result = paused(run, ident)
    for path in sorted((l.WORK / 'reviews').glob('*/' + MANIFEST), key=lambda p: p.stat().st_mtime_ns, reverse=True):
        try:
            verify_bundle(path.parent, run, state)
            return presentation(run, path.parent, state)
        except (ValueError, KeyError, OSError):
            continue
    template = internal(run, (result.get('details') or {}).get('human_decision_template_path') or '')
    dossier = internal(run, result.get('hitl_dossier_path') or state.get('hitl_dossier_path') or '')
    original = l.read(template)
    if original.get('pause_type') != 'human_clarification' or original.get('run_id') != run.name:
        raise ValueError('Clarification template identity differs')
    if original.get('clarified_pir') != state.get('pir'):
        raise ValueError('Clarification template PIR differs from current state')
    before = l.sha(next((run / 'state').glob('*.json')))
    result_hash = l.sha(run / 'run_result.json')
    target = l.WORK / 'reviews' / (run.name + '_clarification_' + uuid.uuid4().hex)
    target.mkdir(parents=True)
    shutil.copyfile(template, target / 'ORIGINAL_CLARIFICATION_TEMPLATE.json')
    shutil.copyfile(dossier, target / 'ORIGINAL_CLARIFICATION_DOSSIER.md')
    l.write_new(target / 'CURRENT_PIR.json', state.get('pir') or {})
    l.write_new(target / 'REQUEST.json', {'request': state.get('nl_prompt'), 'run_id': run.name})
    l.write_new(target / 'COMPATIBILITY_REPORT.json', state.get('pir_context_compatibility') or {})
    draft = copy.deepcopy(original)
    draft.update(respondent_name='', respondent_role='')
    l.write_new(target / 'SUBMITTED_CLARIFICATION.json', draft)
    (target / 'CLARIFICATION.md').write_text(
        '# Problem clarification\n\n'
        'Read the original dossier, request, current PIR and compatibility report.\n'
        'Use reviewer.py clarify --run-dir RUN_DIRECTORY for the terminal control questionnaire.\n'
        'For other structured clarifications, fill respondent_name and respondent_role in SUBMITTED_CLARIFICATION.json.\n'
        'Correct clarified_pir using the supplied schema, including mirrored controls/units.\n'
        'Set status to complete and resolve missing_information, clarification_questions, conflicts and unsupported_elements explicitly.\n'
        'The terminal form resolves only explicitly answered supported controls. This is not formulation approval.\n'
        'The fixed run specification, dataset, scenario, permissions and repair budgets remain binding.\n'
        'Use a fresh run for a different profile or disruption target.\n\n'
        'Submit only when ready using the printed clarify command with --live.\n', encoding='utf-8')
    l.write_new(target / MANIFEST, {'status': 'CLARIFICATION_ONLY', 'run_id': run.name,
        'state_sha256': before, 'pir_sha256': l.stable(state.get('pir') or {}),
        'spec_sha256': l.sha(run / 'run_spec.json'), 'result_sha256': result_hash,
        'repair_counts': counts(state), 'approval_permitted': False,
        'immutable_outputs': {name: l.sha(target / name) for name in sorted(IMMUTABLE)}})
    verify_bundle(target, run, l.current_state(run))
    return presentation(run, target, state)


def presentation(run, view, state):
    pir = state.get('pir') or {}
    return {'status': 'CLARIFICATION_READY', 'run_id': run.name, 'output_dir': str(view),
            'clarification_working_copy': str(view / 'SUBMITTED_CLARIFICATION.json'),
            'questions': pir.get('clarification_questions') or [], 'missing_information': pir.get('missing_information') or [],
            'conflicts': pir.get('conflicts') or [], 'approval_permitted': False,
            'next_command': 'python3.12 reviewer.py clarify --run-dir ' + json.dumps(str(run))
                + ' --clarification-file ' + json.dumps(str(view / 'SUBMITTED_CLARIFICATION.json')) + ' --live',
            'engine_invoked': False, 'provider_calls': 0, 'solver_runs': 0}


def check_contract(pir, spec):
    for key in ('p', 'W', 'T_a', 'T_h'):
        if pir.get('control_parameters', {}).get(key) != spec['instance'][key]:
            raise ValueError('Clarification changes the fixed run control ' + key + '; start a new run')
    expected = spec.get('scenario_payload') or {}
    scenario = pir.get('scenario') or {}
    expected_type = expected.get('type') or {'standard': 'normal', 'hub_failure': 'hub_failure', 'route_blockage': 'route_blockage'}[spec['scenario']]
    if scenario.get('type') != expected_type:
        raise ValueError('Clarification changes the fixed scenario; start a new run')
    for key in ('failed_hubs', 'blocked_arcs', 'arc_direction', 'recovery_policy'):
        if key in expected and scenario.get(key) != expected[key]:
            raise ValueError('Clarification changes the frozen disruption target; start a new run')
    if pir.get('instance_id') != 'mh_10':
        raise ValueError('Clarification changes the fixed dataset; start a new run')
    if any(pir.get('llm_permissions', {}).get(k) is not False for k in
           ('route_generation_allowed', 'data_generation_allowed', 'constraint_relaxation_allowed', 'code_generation_allowed')):
        raise ValueError('Clarification cannot broaden generation permissions')


def preflight(run, response):
    _, ident = l.checked_run(run)
    with l.bound_engine(ident):
        return _preflight(run, response)


def _preflight(run, response):
    """Use the preserved engine's normalizer/schema without a provider or solver."""
    l.verify_engine('M2')
    code = ('import json,sys; from pathlib import Path; '
            'from hlrd_safe.agents.pir_agent import normalize_pir,validate_pir; '
            'd=json.loads(Path(sys.argv[1]).read_text()); s=json.loads(Path(sys.argv[2]).read_text()); '
            'p=normalize_pir(d["clarified_pir"],raw_request=s.get("nl_prompt") or ""); '
            'validate_pir(p); '
            'print(json.dumps(p,allow_nan=False))')
    result = subprocess.run([str(l.python_path()), '-c', code, str(response),
                             str(next((run / 'state').glob('*.json')))],
                            cwd=l.engine('M2'), env=l.child_env('M2'), capture_output=True, text=True)
    if result.returncode:
        raise ValueError('Clarified PIR failed the preserved engine schema/normalizer: ' + result.stderr[-2000:])
    pir = json.loads(result.stdout)
    if str(pir.get('status') or '').lower() != 'complete' or any(pir.get(k) for k in
            ('missing_information', 'clarification_questions', 'conflicts', 'unsupported_elements')):
        raise ValueError('Clarification remains incomplete, conflicting or unsupported')
    check_contract(pir, l.read(run / 'run_spec.json'))
    return pir


# Typed public controls supported by the terminal form. Unknown questions stay
# unresolved rather than being silently interpreted as one of these controls.
CONTROL_LABELS = {'p': 'Required hub count p (integer)', 'W': 'Total OD demand W (native demand units)',
                  'T_a': 'Access time limit T_a (hours)', 'T_h': 'Inter-hub time limit T_h (hours)'}


def control_issue(text, keys):
    if not isinstance(text, str):
        return False
    aliases = {'p': r'(?<!\w)p(?!\w)|number of hubs|hub count',
               'W': r'(?<!\w)W(?!\w)|total (?:OD )?demand',
               'T_a': r'(?<!\w)T_a(?!\w)|access(?: route)? time',
               'T_h': r'(?<!\w)T_h(?!\w)|(?:inter.hub|hub.route) time'}
    # Never resolve a multi-control question while another mentioned control is missing.
    mentioned = {key for key, pattern in aliases.items() if re.search(pattern, text)}
    return bool(mentioned) and mentioned.issubset(keys)


def questionnaire(a):
    from .questionnaire import ask, multiline, Cancelled
    prepared = prepare(a)
    if not sys.stdin.isatty():
        return prepared
    run, ident = l.checked_run(a.run_dir)
    state, _ = paused(run, ident)
    view = Path(prepared['output_dir'])
    verify_bundle(view, run, state)
    original = l.read(view / 'ORIGINAL_CLARIFICATION_TEMPLATE.json')
    data = copy.deepcopy(original)
    pir = data['clarified_pir']
    print('\nM2 PROBLEM CLARIFICATION\nRun: ' + run.name)
    print('This records request information, not formulation approval. Type :cancel to stop.')
    for label, key in [('Question', 'clarification_questions'), ('Missing information', 'missing_information'),
                       ('Conflict', 'conflicts'), ('Unsupported element', 'unsupported_elements')]:
        for item in pir.get(key) or []:
            print(label + ': ' + str(item))
    controls = pir.setdefault('control_parameters', {})
    keys = {k for k in CONTROL_LABELS if controls.get(k) is None}
    # Existing conflicting controls are also editable when the question names them.
    for key in CONTROL_LABELS:
        if any(control_issue(item, {key}) for field in ('clarification_questions', 'missing_information', 'conflicts')
               for item in pir.get(field) or []):
            keys.add(key)
    fields = ('missing_information', 'clarification_questions', 'conflicts', 'unsupported_elements')
    unresolved = [item for field in fields for item in pir.get(field) or []
                  if field == 'unsupported_elements' or not control_issue(item, keys)]
    if not keys or unresolved:
        print('The terminal control form cannot safely interpret this question. '
              'The bound structured response remains available; no issue was cleared.')
        return dict(prepared, terminal_questionnaire='UNSUPPORTED_QUESTION', unresolved_questions=unresolved)
    try:
        data['respondent_name'] = ask('Respondent name — required')
        data['respondent_role'] = ask('Role — required')
        operational = pir.setdefault('operational_specification', {})
        for key in CONTROL_LABELS:
            if key not in keys:
                continue
            while True:
                raw = ask(CONTROL_LABELS[key] + ' — required')
                try:
                    value = int(raw) if key == 'p' else float(raw)
                    if not math.isfinite(value) or value <= 0:
                        raise ValueError()
                    if value != l.read(run / 'run_spec.json')['instance'][key]:
                        print('That answer differs from this experiment specification. '
                              'Enter the intended value for this run, or :cancel and start a different run.')
                        continue
                    break
                except (ValueError, OverflowError):
                    print('Enter a positive ' + ('integer.' if key == 'p' else 'finite number.'))
            controls[key] = value
            if key == 'p':
                operational['number_of_hubs'] = value
            elif key == 'W':
                operational.setdefault('demand', {})['value'] = value
            elif key in ('T_a', 'T_h'):
                field = 'access_route_time_limit' if key == 'T_a' else 'hub_route_time_limit'
                operational.setdefault(field, {}).update(value=value, unit='hours')
        data['comments'] = multiline('Comments — optional')
        for field in fields:
            pir[field] = [item for item in pir.get(field) or [] if not control_issue(item, keys)]
        pir['status'] = 'complete'
        with tempfile.TemporaryDirectory(prefix='hlrd-clarification-preview-') as temp:
            snapshot = Path(temp) / 'response.json'
            l.write_new(snapshot, data)
            preflight(run, snapshot)
        verify_bundle(view, run, l.current_state(run))
        print('\nCLARIFICATION PREVIEW')
        print(json.dumps({'run_id': run.name, 'respondent_name': data['respondent_name'],
            'respondent_role': data['respondent_role'], 'answers': {key: controls[key] for key in CONTROL_LABELS if key in keys},
            'comments': data['comments'], 'approval_recorded': False}, indent=2))
        print('SAVE records this clarification only. It does not resume execution.')
        if ask('Type SAVE to confirm; any other answer cancels', required=False) != 'SAVE':
            raise Cancelled()
        # Recheck all bindings after the human has read the preview.
        paused(run, ident)
        verify_bundle(view, run, l.current_state(run))
        saved = view / ('SAVED_CLARIFICATION_' + uuid.uuid4().hex + '.json')
        l.write_new(saved, data)
        l.write_new(saved.with_suffix('.receipt.json'), {'run_id': run.name,
            'saved_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
            'response_sha256': l.sha(saved), 'manifest_sha256': l.sha(view / MANIFEST),
            'approval_recorded': False})
        command = 'python3.12 reviewer.py clarify --run-dir ' + json.dumps(str(run)) + ' --live'
        print('Saved: ' + str(saved) + '\nWhen ready to continue execution:\n' + command)
        return {'status': 'CLARIFICATION_SAVED', 'run_id': run.name, 'file': str(saved),
                'next_command': command, 'approval_recorded': False, 'engine_invoked': False,
                'provider_calls': 0, 'solver_runs': 0}
    except (Cancelled, EOFError, KeyboardInterrupt):
        print('Cancelled. No clarification saved; execution was not resumed.')
        return {'status': 'CANCELLED', 'clarification_saved': False, 'engine_invoked': False}


def saved_response(run, state):
    for manifest in sorted((l.WORK / 'reviews').glob('*/' + MANIFEST),
                           key=lambda p: p.stat().st_mtime_ns, reverse=True):
        if l.read(manifest).get('run_id') != run.name:
            continue
        # An invalid matching view/receipt is an error, never a fallback to old input.
        verify_bundle(manifest.parent, run, state)
        responses = sorted(manifest.parent.glob('SAVED_CLARIFICATION_*.receipt.json'),
                           key=lambda p: p.stat().st_mtime_ns, reverse=True)
        if not responses:
            continue
        receipt_path = responses[0]
        source = receipt_path.with_name(receipt_path.name.replace('.receipt.json', '.json'))
        receipt = l.read(receipt_path)
        if (receipt_path.is_symlink() or source.is_symlink() or receipt.get('run_id') != run.name
                or receipt.get('response_sha256') != l.sha(source)
                or receipt.get('manifest_sha256') != l.sha(manifest)):
            raise ValueError('Saved clarification or receipt changed; prepare a new response')
        return source
    raise ValueError('No saved terminal clarification; run clarify without --live first')


def clarify(a):
    if not a.live:
        if a.clarification_file is not None:
            raise ValueError('Submitting a clarification file requires --live; preparation alone makes no calls')
        return questionnaire(a)
    run, ident = l.checked_run(a.run_dir)
    state, _ = paused(run, ident)
    source = Path(a.clarification_file) if a.clarification_file is not None else saved_response(run, state)
    if source.is_symlink() or not source.is_file():
        raise ValueError('Clarification response is missing or linked')
    source = source.resolve()
    manifest = verify_bundle(source.parent, run, state)
    data = l.read(source)
    allowed = {'pause_type', 'run_id', 'comments', 'clarified_pir', 'respondent_name', 'respondent_role'}
    if (not isinstance(data, dict) or set(data) - allowed or data.get('pause_type') != 'human_clarification'
            or data.get('run_id') != run.name or not isinstance(data.get('clarified_pir'), dict)):
        raise ValueError('Clarification requires its own run identity and PIR; approval fields are forbidden')
    for key in ('respondent_name', 'respondent_role'):
        if not str(data.get(key) or '').strip():
            raise ValueError('Missing clarification respondent field: ' + key)
    with tempfile.TemporaryDirectory(prefix='hlrd-clarification-') as temp:
        snapshot = Path(temp) / 'response.json'
        l.write_new(snapshot, data)
        pir = preflight(run, snapshot)
    # Bind exactly the response that was validated; reject concurrent edits before sealing.
    if data != l.read(source):
        raise ValueError('Clarification changed during validation')
    verify_bundle(source.parent, run, l.current_state(run))
    sealed = run / ('clarification_' + uuid.uuid4().hex + '.json')
    l.write_new(sealed, data)
    l.write_new(sealed.with_suffix('.binding.json'), {'run_id': run.name, 'pause_type': 'human_clarification',
        'submitted_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'clarification_sha256': l.sha(sealed), 'normalized_pir_sha256': l.stable(pir),
        'state_sha256': manifest['state_sha256'], 'spec_sha256': manifest['spec_sha256'],
        'repair_counts_before': counts(state), 'approval_recorded': False})
    if l.sha(next((run / 'state').glob('*.json'))) != manifest['state_sha256']:
        raise ValueError('Checkpoint changed during clarification submission')
    output = l.execute(run, ident, sealed)
    after = counts(l.current_state(run))
    if any(after[k] < counts(state)[k] for k in after):
        raise ValueError('Engine repair history regressed; preserve evidence and inspect')
    output['clarification_submitted'] = True
    return output
