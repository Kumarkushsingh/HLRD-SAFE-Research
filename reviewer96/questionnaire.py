"""Portable, explicit human questionnaire; saves a bound draft, never executes an engine."""
import argparse
import copy
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from . import launcher as l


class Cancelled(Exception):
    pass


def ask(label, required=True):
    while True:
        value = input(label + ': ').strip()
        if value == ':cancel':
            raise Cancelled()
        if value or not required:
            return value
        print('Required. Enter a value, or :cancel to stop without saving.')


def multiline(label, required=False):
    while True:
        print(label)
        print('Type multiple lines; a line containing only . finishes. '
              + ('Text is required.' if required else 'Press Enter on the first line to skip.'))
        lines = []
        while True:
            line = input()
            if line.strip() == ':cancel':
                raise Cancelled()
            if line.strip() == '.' or (not lines and not line.strip()):
                break
            lines.append(line)
        value = '\n'.join(lines).strip()
        if value or not required:
            return value
        print('Specific changes or a rejection reason are required.')


def choose_run(path=None):
    if path:
        run, ident = l.checked_run(path)
        if ident['system'] != 'M2':
            raise ValueError('The human questionnaire applies to M2 only')
        return run, ident
    rows = []
    for run in (l.WORK / 'runs').glob('*'):
        if not run.is_dir():
            continue
        try:
            actual, ident = l.checked_run(run)
            if ident['system'] == 'M2':
                result = l.read(actual / 'run_result.json')
                state = l.current_state(actual)
                active = result.get('status') not in ('PASS', 'FAIL') and state.get('next_action') in (
                    'await_hitl_review', 'await_human_repair_feedback', 'await_human_clarification')
                rows.append((active, actual.stat().st_mtime_ns, actual, ident))
        except (ValueError, KeyError, OSError):
            continue
    if not rows:
        raise ValueError('No fresh M2 run found')
    active = [r for r in rows if r[0]]
    choices = sorted(active or rows, key=lambda x: x[1], reverse=True)
    if not active or len(choices) == 1:
        return choices[0][2:]
    if not sys.stdin.isatty():
        raise ValueError('Several paused M2 runs exist; supply --run-dir explicitly')
    print('Select the paused run. No default:')
    for number, row in enumerate(choices, 1):
        print(str(number) + '. ' + row[2].name)
    while True:
        value = ask('Run number — required')
        if value.isdigit() and 1 <= int(value) <= len(choices):
            return choices[int(value) - 1][2:]
        print('Choose one of the listed run numbers.')


def find_view(run, kind, check=True):
    name = 'COMPLETE_MANIFEST.json' if kind == 'decision' else 'FEEDBACK_MANIFEST.json'
    candidates = []
    state = l.current_state(run)
    state_path = next((run / 'state').glob('*.json'))
    for path in (l.WORK / 'reviews').rglob(name):
        try:
            if path.is_symlink() or path.parent.is_symlink():
                continue
            manifest = l.read(path)
            if manifest.get('run_id') != run.name:
                continue
            if check:
                if kind == 'decision':
                    l.verify_review_bundle(path.parent, run, state, state_path)
                else:
                    from .continuation import verify_feedback_bundle
                    verify_feedback_bundle(path.parent, run, state)
            candidates.append(path)
        except (ValueError, KeyError, OSError):
            continue
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime_ns).parent.resolve()


def open_pdf(path):
    if os.name == 'nt':
        os.startfile(str(path))
    else:
        command = 'open' if sys.platform == 'darwin' else 'xdg-open'
        try:
            subprocess.run([command, str(path)], check=True)
        except (OSError, subprocess.SubprocessError):
            print('Automatic opening unavailable. Open the printed PDF path in your viewer.')


def saved_input(run, kind):
    record = l.read(run / 'questionnaire_ready.json')
    state_path = next((run / 'state').glob('*.json'))
    if record.get('kind') != kind or record.get('run_id') != run.name:
        raise ValueError('No matching saved questionnaire decision/guidance')
    if record.get('state_sha256') != l.sha(state_path):
        raise ValueError('Saved questionnaire is stale; review the current candidate')
    path = Path(record['file']).resolve()
    root = (l.WORK / 'reviews').resolve()
    if root not in path.parents or path.is_symlink() or not path.is_file():
        raise ValueError('Saved questionnaire file is missing or outside the review folder')
    if l.sha(path) != record['file_sha256']:
        raise ValueError('Saved questionnaire file changed')
    manifest = path.parent / ('COMPLETE_MANIFEST.json' if kind == 'decision' else 'FEEDBACK_MANIFEST.json')
    if l.sha(manifest) != record['manifest_sha256']:
        raise ValueError('Saved questionnaire presentation changed')
    return path


def save(run, view, kind, data, state_sha, draft_sha):
    """New files only; a separate pointer enables path-free continuation."""
    state_path = next((run / 'state').glob('*.json'))
    if l.sha(state_path) != state_sha:
        raise ValueError('Candidate changed during review; nothing saved')
    if kind == 'decision':
        l.verify_review_bundle(view, run, l.current_state(run), state_path)
    else:
        from .continuation import verify_feedback_bundle
        verify_feedback_bundle(view, run, l.current_state(run))
    template = view / ('ORIGINAL_DECISION_TEMPLATE.json' if kind == 'decision' else 'ORIGINAL_FEEDBACK_TEMPLATE.json')
    if l.sha(template) != draft_sha:
        raise ValueError('Original template changed during review')
    uid = uuid.uuid4().hex
    target = view / ('SAVED_' + kind.upper() + '_' + uid + '.json')
    manifest = view / ('COMPLETE_MANIFEST.json' if kind == 'decision' else 'FEEDBACK_MANIFEST.json')
    l.write_new(target, data)
    record = {'kind': kind, 'run_id': run.name, 'state_sha256': state_sha,
              'file': str(target), 'file_sha256': l.sha(target),
              'manifest_sha256': l.sha(manifest), 'attested': True,
              'engine_invoked': False}
    l.write_new(run / 'questionnaire_records' / (uid + '.json'), record)
    temp = run / ('questionnaire_ready_' + uid + '.tmp')
    l.write_new(temp, record)
    os.replace(temp, run / 'questionnaire_ready.json')
    return target


def questionnaire(a):
    try:
        run, ident = choose_run(a.run_dir)
        result = l.read(run / 'run_result.json')
        state = l.current_state(run)
        print('\nM2 HUMAN REVIEW\nRun: ' + run.name)
        if result.get('status') in ('PASS', 'FAIL', 'COMPLETED') or state.get('next_action') == 'complete':
            print('READ-ONLY: this run is completed or terminal. No decision can be created.')
            print(json.dumps({k: result.get(k) for k in ('status', 'validated_feasible', 'next_action')}, indent=2))
            view = find_view(run, 'decision', check=False)
            if view:
                pdf = view / 'COMPLETE_DOSSIER.pdf'
                manifest = l.read(view / 'COMPLETE_MANIFEST.json')
                if pdf.is_file() and not pdf.is_symlink() and l.sha(pdf) == manifest.get('pdf_sha256'):
                    print('Historical dossier: ' + str(pdf))
                    if a.open:
                        open_pdf(pdf)
            return {'status': 'READ_ONLY', 'run_directory': str(run), 'decision_saved': False}
        if state.get('next_action') == 'await_human_clarification':
            from .clarification import prepare
            print('PROBLEM CLARIFICATION — formulation approval is unavailable.')
            return prepare(a)
        if not sys.stdin.isatty():
            raise ValueError('Questionnaire requires an interactive terminal; JSON-file submission remains available')
        action = state.get('next_action')
        if action not in ('await_hitl_review', 'await_human_repair_feedback'):
            raise ValueError('Run is not at a human decision or guidance pause')
        kind = 'decision' if action == 'await_hitl_review' else 'feedback'
        view = find_view(run, kind)
        prepared_now = view is None
        if view is None:
            print('Preparing the current dossier automatically. No provider call is made.')
            l.review(argparse.Namespace(run_dir=run, open=False))
            view = find_view(run, kind)
        if view is None:
            raise ValueError('Current bound dossier unavailable; fix rendering and try again')
        state_path = next((run / 'state').glob('*.json'))
        state_sha = l.sha(state_path)
        template = view / ('ORIGINAL_DECISION_TEMPLATE.json' if kind == 'decision' else 'ORIGINAL_FEEDBACK_TEMPLATE.json')
        draft_sha = l.sha(template)
        data = copy.deepcopy(l.read(template))
        if kind == 'decision':
            pdf = view / 'COMPLETE_DOSSIER.pdf'
            print('Dossier saved automatically: ' + str(pdf))
            print('Keep this PDF here; copy it if sharing.')
            if a.open:
                open_pdf(pdf)
        else:
            print('GUIDANCE ONLY — approval is unavailable.')
            print('Review folder: ' + str(view))
            print('Read ORIGINAL_FEEDBACK_DOSSIER.md, FAILING_FORMULATION.json and CHECKER_REPORTS.json.')
        if prepared_now or a.open:
            print('Read the dossier first. No questionnaire has started and no decision was saved.')
            print('When ready: python3.12 reviewer.py decide --run-dir "' + str(run) + '"')
            return {'status': 'DOSSIER_READY', 'run_directory': str(run),
                    'decision_saved': False, 'engine_invoked': False}
        print('\nRequired fields are labelled. Type :cancel at any prompt to stop without saving.')
        data['expert_name'] = ask('Reviewer name — required')
        data['reviewer_role'] = ask('Role — required (for example, Student researcher)')
        if kind == 'decision':
            options = {'1': 'APPROVED', '2': 'NEEDS_REVISION', '3': 'REJECTED'}
            while True:
                choice = ask('Decision — required, no default: 1 APPROVED / 2 NEEDS_REVISION / 3 REJECTED')
                decision = options.get(choice, choice)
                if decision in options.values():
                    break
                print('Choose 1, 2, 3 or the exact decision name.')
            data['expert_decision'] = decision
        else:
            data.pop('expert_decision', None)
            decision = None
        data['comments'] = multiline('Comments — optional')
        required = kind == 'feedback' or decision != 'APPROVED'
        changes = multiline('Required changes / reason — ' + ('required' if required else 'optional'), required)
        data['required_revisions'] = changes.splitlines() if changes else []
        data['issues'] = []
        attestation = data.get('attestation') or 'I reviewed the displayed candidate and its supporting review dossier.'
        print('\nAttestation: ' + str(attestation))
        while ask('Type REVIEWED to attest, or :cancel') != 'REVIEWED':
            print('Explicit attestation is required.')
        data['reviewed_at'] = dt.datetime.now(dt.timezone.utc).isoformat()
        print('\nDECISION PREVIEW — UTC timestamp added automatically')
        print(json.dumps(data, indent=2, ensure_ascii=False))
        print('\nSAVE only records this decision/guidance. It makes no provider call and does not resume execution.')
        if ask('Type SAVE to confirm; any other answer cancels') != 'SAVE':
            raise Cancelled()
        target = save(run, view, kind, data, state_sha, draft_sha)
        command = 'resume' if kind == 'decision' else 'feedback'
        print('\nSaved: ' + str(target))
        print('When ready to resume paid execution, run this separate command:')
        print('python3.12 reviewer.py ' + command + ' --run-dir "' + str(run) + '" --live')
        return {'status': 'DECISION_SAVED' if kind == 'decision' else 'GUIDANCE_SAVED',
                'file': str(target), 'run_directory': str(run), 'engine_invoked': False}
    except (Cancelled, EOFError, KeyboardInterrupt):
        print('\nCancelled. No new decision submitted; the run remains paused.')
        return {'status': 'CANCELLED', 'decision_saved': False, 'engine_invoked': False}
