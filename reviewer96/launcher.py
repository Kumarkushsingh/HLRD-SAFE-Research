"""Explicit setup / fresh execution / human review, separate from published data."""
import argparse
import copy
from contextlib import contextmanager
from contextvars import ContextVar
import datetime as dt
import getpass
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import uuid
import venv
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'outputs' / 'reviewer96'
SYSTEMS = {'M0': ('M0_source', 'M0_campaign', 'standalone_llm'),
           'M1': ('M1_original_source', 'M1_original_continuation', 'llm_plus_verification'),
           'M2': ('M2_source', 'M2_final', 'hlrd_safe_agentic')}
IMAGE = 'hlrd-safe-codegen-worker:reviewer-5.42.96-grb14'
PDF_IMAGE = 'hlrd-safe-review-pdf:5.42.96'

def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''): h.update(b)
    return h.hexdigest()

def stable(d):
    return hashlib.sha256(json.dumps(d, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()

def write_new(p, d):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x', encoding='utf-8') as f: json.dump(d, f, indent=2)

def clean_env():
    # Never inherit a previous campaign's approval, engine, or qualification settings.
    return {k: v for k, v in os.environ.items() if not k.startswith('HLRD_SAFE_') and k not in ('PYTHONPATH', 'PYTHONHOME')}

def python_path():
    p = WORK / 'venv'
    return p / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')

_BOUND_ENGINE_REVISION = ContextVar('reviewer_engine_revision', default=None)


@contextmanager
def bound_engine(ident):
    """Keep old runs on their original engine; never silently change a qualification."""
    from .engine_overlay import REVISION, M2_ARC_SCOPE_REVISION, M2_RENDER_REVISION, M2_REPAIR_REVISION
    system = ident['system']
    recorded = ident.get('engine_revision', REVISION if system in ('M1', 'M2') else 'archived')
    allowed = {REVISION, M2_ARC_SCOPE_REVISION, M2_RENDER_REVISION, M2_REPAIR_REVISION} if system == 'M2' else {REVISION} if system == 'M1' else {'archived'}
    if recorded not in allowed:
        raise ValueError('Unknown run engine revision; no fallback')
    token = _BOUND_ENGINE_REVISION.set((system, recorded))
    try:
        yield
    finally:
        _BOUND_ENGINE_REVISION.reset(token)


def engine_revision(system):
    if system not in ('M1', 'M2'):
        return 'archived'
    from .engine_overlay import revision
    active = _BOUND_ENGINE_REVISION.get()
    return active[1] if active and active[0] == system else revision(system)


def engine(system):
    name = system + '_' + engine_revision(system) if system in ('M1', 'M2') else system
    return WORK / 'engines' / name

def child_env(system):
    e = clean_env()
    p = engine(system)
    e['PYTHONPATH'] = str(p / 'src') + os.pathsep + str(p)
    e['PYTHONDONTWRITEBYTECODE'] = '1'
    return e

def call(cmd, **kw):
    subprocess.run([str(x) for x in cmd], check=True, **kw)

def asset():
    from hlrd_safe.evidence import catalog
    c = catalog(ROOT)
    p = ROOT / c['pack']
    if not p.is_file() or sha(p) != c['pack_sha256']:
        raise ValueError('Verified evidence asset required. Run: python reviewer.py fetch-evidence')
    return p, c

def fetch_evidence():
    m = read(ROOT / 'artifacts/asset.json')
    target = ROOT / 'artifacts' / m['file']
    if target.is_file():
        if sha(target) != m['sha256']: raise ValueError('Existing evidence differs; preserve it and inspect before retrying')
        return {'status': 'PASS', 'existing_verified_asset': str(target)}
    url = 'https://github.com/Kumarkushsingh/HLRD-SAFE-Research/releases/download/' + m['release_tag'] + '/' + m['file']
    # Public submission assets are supported. Private users may place the asset manually.
    fd, temp = tempfile.mkstemp(prefix='evidence-', dir=target.parent)
    os.close(fd)
    try:
        with urllib.request.urlopen(url, timeout=60) as response, open(temp, 'wb') as f:
            shutil.copyfileobj(response, f)
        if Path(temp).stat().st_size != m['size_bytes'] or sha(temp) != m['sha256']:
            raise ValueError('Downloaded evidence size/hash mismatch')
        if target.exists(): raise ValueError('Evidence appeared concurrently; refusing replacement')
        Path(temp).rename(target)
    finally:
        Path(temp).unlink(missing_ok=True)
    return {'status': 'PASS', 'asset': str(target)}

def source_rows(system):
    _, c = asset()
    return c['groups'][SYSTEMS[system][0]]['files']

def verify_engine(system):
    p = engine(system)
    record = read(p / 'reviewer96_identity.json')
    if record['system'] != system: raise ValueError('Wrong engine identity')
    for f in record['files']:
        q = p / f['path']
        if not q.is_file() or sha(q) != f['sha256']: raise ValueError('Runtime source/input changed: ' + f['path'])
    return record

def restore(system):
    from hlrd_safe.evidence import materialize
    p = engine(system)
    if p.exists(): return verify_engine(system)
    materialize(ROOT, SYSTEMS[system][0], p)
    provenance = read(ROOT / 'release/5.42.96/input_provenance.json')
    for f in provenance['files']:
        if not f['path'].startswith('data/'): continue
        src = ROOT / 'release/5.42.96/runtime_inputs' / f['path']
        if sha(src) != f['sha256']: raise ValueError('Bundled input hash mismatch')
        out = p / f['path']
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() and sha(out) != f['sha256']: raise ValueError('Conflicting restored input')
        if not out.exists(): shutil.copyfile(src, out)
    # Keep published source in the immutable asset; disclose this platform-only working-copy overlay.
    overlays = []
    rel = 'src/hlrd_safe/security/named_native_runner.py'
    file = p / rel
    original = file.read_bytes()
    old = "f'{os.getuid()}:{os.getgid()}'"
    new = "f'{getattr(os, \"getuid\", lambda: 10001)()}:{getattr(os, \"getgid\", lambda: 10001)()}'"
    text = original.decode()
    if old in text:
        file.write_bytes(text.replace(old, new).encode())
        overlays.append({'path': rel, 'original_sha256': hashlib.sha256(original).hexdigest(),
                         'working_sha256': sha(file), 'reason': 'Windows lacks getuid/getgid; use worker UID/GID 10001 there. POSIX behavior unchanged.'})
    from .engine_overlay import apply as apply_checker_overlay, REVISION, M2_RENDER_REVISION, M2_REPAIR_REVISION
    selected = engine_revision(system)
    checker_overlays, added = apply_checker_overlay(
        p, system, include_arc_scope_alias=selected != REVISION,
        include_domain_reference=selected in {M2_RENDER_REVISION, M2_REPAIR_REVISION},
        include_settings_repair=selected == M2_REPAIR_REVISION)
    overlays.extend(checker_overlays)
    files = [{'path': rel, 'sha256': sha(p / rel)} for rel in added]
    for f in source_rows(system): files.append({'path': f['path'], 'sha256': sha(p / f['path'])})
    for f in provenance['files']:
        if f['path'].startswith('data/'): files.append({'path': f['path'], 'sha256': f['sha256']})
    record = {'version': '5.42.96', 'system': system, 'source_group': SYSTEMS[system][0],
              'overlays': overlays, 'files': files, 'historical_evidence_modified': False,
              'checker_revision': selected}
    write_new(p / 'reviewer96_identity.json', record)
    return record

def template(system, profile, scenario):
    pack, c = asset()
    rows = c['groups'][SYSTEMS[system][1]]['files']
    row = next(f for f in rows if f['path'] == 'experiment_plan.json')
    with zipfile.ZipFile(pack) as z: plan = json.loads(z.read('objects/' + row['sha256']))
    found = [r for r in plan['runs'] if r['instance']['instance_id'] == profile and r['scenario'] == scenario and r['configuration'] == SYSTEMS[system][2]]
    if len(found) != 1: raise ValueError('Expected exactly one source specification')
    return copy.deepcopy(found[0]), row['sha256']

def fresh_spec(system, source, model, endpoint):
    s = copy.deepcopy(source)
    old_id = s['run_id']
    rid = 'reviewer96_' + system.lower() + '_' + dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:10]
    s.update(run_id=rid, experiment_id=rid, evidence_mode='live_api', model_name=model, provider_base_url=endpoint)
    meta = s.setdefault('metadata', {})
    for k in list(meta):
        if any(t in k for t in ('authorization', 'authorized', 'checkpoint', 'campaign', 'carried', 'cohort', 'schedule', 'protocol_bundle', 'qualification_gate', 'preserved_', 'plan_binding')): meta.pop(k)
    meta.update(candidate_id='candidate_' + rid, plan_role='reviewer_fresh_example', cohort_role='not_for_paper', fresh_initial_formulation_required=True, cross_repetition_memory_allowed=False)
    for k, v in list(s['data_paths'].items()):
        if Path(v).is_absolute(): raise ValueError('Historical absolute input requires audited relocation: ' + k)
        resolved = engine(system) / v
        if not resolved.exists(): raise ValueError('Missing runtime input: ' + v)
        s['data_paths'][k] = str(resolved)
    return s, old_id

def qualification_env(system, q):
    verify_engine(system)
    code = 'import json,sys; from hlrd_safe.security.named_profile import qualified_environment; print(json.dumps(qualified_environment(sys.argv[1],sys.argv[2])))'
    r = subprocess.run([str(python_path()), '-c', code, str(q), str(engine(system))],
                       cwd=engine(system), env=child_env(system), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

def licence():
    value = os.environ.get('HLRD_SAFE_NAMED_LICENSE_FILE') or getpass.getpass('Host named Gurobi licence path (hidden, not saved): ').strip()
    p = Path(value).expanduser().resolve()
    if not p.is_file(): raise ValueError('Licence file not found')
    return str(p)

def setup(a):
    if not a.system: raise ValueError('--system M0, M1, or M2 required')
    if sys.version_info[:2] != (3, 12): raise ValueError('Live setup requires Python 3.12; offline package supports its documented matrix')
    restore(a.system)
    WORK.mkdir(parents=True, exist_ok=True)
    if not python_path().exists(): venv.EnvBuilder(with_pip=True).create(WORK / 'venv')
    call([python_path(), '-m', 'pip', 'install', '-r', ROOT / 'release/5.42.96/live-requirements.lock.txt'])
    if a.offline:
        return {'status': 'PASS', 'system': a.system, 'scope': 'offline_engine_prepared', 'provider_calls': 0, 'solver_runs': 0}
    call(['docker', 'info'], stdout=subprocess.DEVNULL)
    worker_tag = IMAGE + '-' + a.system.lower() + '-' + uuid.uuid4().hex[:12]
    call([python_path(), engine(a.system) / 'scripts/build_codegen_worker_image.py', '--gurobipy-version', '14.0.0', '--tag', worker_tag], cwd=engine(a.system), env=child_env(a.system))
    # Independent renderer image means reviewers need no host LaTeX installation.
    call(['docker', 'build', '-t', PDF_IMAGE, ROOT / 'docker/review-pdf'])
    qdir = WORK / 'qualifications' / (a.system + '_' + uuid.uuid4().hex)
    env = child_env(a.system)
    env['HLRD_SAFE_NAMED_LICENSE_FILE'] = licence()
    call([python_path(), engine(a.system) / 'scripts/freeze_experiment_environment.py',
          '--repository-root', engine(a.system), '--execution-profile', 'named_native', '--container-runtime', 'docker',
          '--container-image', worker_tag, '--environment-output', qdir / 'environment.json',
          '--source-manifest-output', qdir / 'source_manifest.json', '--lock-output', qdir / 'requirements.lock.txt',
          '--qualification-output', qdir / 'backend_qualification.json'], cwd=engine(a.system), env=env)
    qualification_env(a.system, qdir / 'backend_qualification.json')
    settings = WORK / ('settings_' + a.system + '.json')
    # Atomic replace only this mutable local pointer; all qualification reports are retained.
    new = settings.with_suffix('.tmp')
    new.write_text(json.dumps({'system': a.system, 'qualification': str(qdir / 'backend_qualification.json'),
                               'platform': platform.platform(), 'machine': platform.machine()}, indent=2))
    new.replace(settings)
    return {'status': 'PASS', 'system': a.system, 'provider_calls': 0, 'scope': 'local_backend_qualification'}

def current_state(run):
    states = list((run / 'state').glob('*.json'))
    if len(states) != 1: raise ValueError('Expected one saved state')
    return read(states[0])

def checked_run(path):
    run = Path(path).resolve()
    if run.parent != (WORK / 'runs').resolve(): raise ValueError('Only fresh reviewer96 runs may be resumed')
    ident = read(run / 'reviewer96_run.json')
    if ident['included_in_published_results'] is not False or ident['run_id'] != run.name: raise ValueError('Invalid fresh-run identity')
    if sha(run / 'run_spec.json') != ident['spec_sha256']: raise ValueError('Run specification changed')
    if read(run / 'run_spec.json')['configuration'] != SYSTEMS[ident['system']][2]: raise ValueError('System mismatch')
    return run, ident

def backend_probe(env):
    expected = env['HLRD_SAFE_CODEGEN_IMAGE_ID']
    actual = subprocess.run(['docker', 'image', 'inspect', '--format', '{{.Id}}', env['HLRD_SAFE_CODEGEN_WORKER_IMAGE']], capture_output=True, text=True, check=True).stdout.strip()
    if actual != expected: raise ValueError('Qualified worker image changed; rerun setup')
    runtime = subprocess.run(['docker', '--version'], capture_output=True, text=True, check=True).stdout.strip()
    if runtime != env['HLRD_SAFE_CONTAINER_RUNTIME_VERSION']: raise ValueError('Docker runtime changed; rerun setup')
    call(['docker', 'run', '--rm', '--network', 'none', '--read-only', '--cap-drop', 'ALL',
          '--security-opt', 'no-new-privileges', '--memory', '1g', '--cpus', '2', '--pids-limit', '128',
          '--env', 'PYTHONDONTWRITEBYTECODE=1', '--entrypoint', 'python', expected, '-I', '-c',
          'import gurobipy as gp; e=gp.Env(); m=gp.Model(env=e); m.dispose(); e.dispose()'], stdout=subprocess.DEVNULL)


def execute(run, ident, decision=None):
    with bound_engine(ident):
        return _execute(run, ident, decision)


def _execute(run, ident, decision=None):
    system = ident['system']
    from .continuation import preserve_attempt
    preserve_attempt(run, 'engine_invocation')
    from .qualification_binding import effective_identity
    ident = effective_identity(run, ident)
    env = child_env(system)
    q = Path(ident['qualification'])
    if sha(q) != ident['qualification_sha256']: raise ValueError('Qualification changed')
    env.update(qualification_env(system, q))
    backend_probe(env)
    env['HLRD_SAFE_NAMED_LICENSE_FILE'] = licence()
    # An actual host-licence probe occurs before asking for a paid-provider key.
    probe = 'import gurobipy as gp; import os; os.environ["GRB_LICENSE_FILE"]=os.environ["HLRD_SAFE_NAMED_LICENSE_FILE"]; e=gp.Env(); m=gp.Model(env=e); m.dispose(); e.dispose()'
    call([python_path(), '-c', probe], env=env, stdout=subprocess.DEVNULL)
    key = os.environ.get('OPENAI_API_KEY') or getpass.getpass('Provider API key (hidden, not saved): ').strip()
    if not key: raise ValueError('API key required')
    env.update(OPENAI_API_KEY=key, HLRD_SAFE_EXPERIMENT_RUN_SPEC=str(run / 'run_spec.json'), HLRD_SAFE_EXPERIMENT_RUN_DIR=str(run))
    if decision: env['HLRD_SAFE_HITL_DECISION'] = str(decision)
    log = run / ('invocation_' + uuid.uuid4().hex + '.log')
    with log.open('x', encoding='utf-8') as f:
        call([python_path(), engine(system) / 'scripts/run_three_configuration_case.py'], cwd=engine(system), env=env, stdout=f, stderr=subprocess.STDOUT)
    result = read(run / 'run_result.json')
    output = {k: result.get(k) for k in ('run_id', 'status', 'next_action', 'validated_feasible', 'failure_classification')}
    output['run_directory'] = str(run)
    output['execution_qualification_sha256'] = ident['qualification_sha256']
    output['active_qualification_binding_sha256'] = ident.get('active_qualification_binding_sha256')
    if result.get('next_action') == 'await_human_clarification':
        output['clarification_command'] = 'python reviewer.py clarify --run-dir ' + json.dumps(str(run))
        output['clarification_instruction'] = 'Answer the terminal clarification questionnaire and SAVE, then use clarify --live to continue; this does not approve a formulation'
    if result.get('next_action') == 'await_human_repair_feedback': output['feedback_instruction'] = 'Run reviewer.py review for a guidance-only bundle, then reviewer.py feedback --feedback-file PATH --live'
    if result.get('status') == 'AWAITING_RETRY': output['recovery_instruction'] = 'Use reviewer.py recover --run-dir RUN --live; previous attempt evidence will be preserved'
    if result.get('next_action') in ('await_hitl_review', 'await_human_repair_feedback'):
        output['questionnaire_command'] = 'python reviewer.py decide --run-dir "' + str(run) + '"'
    if result.get('next_action') == 'await_hitl_review': output['review_command'] = 'python reviewer.py review --run-dir "' + str(run) + '" --open'
    return output

def start(a):
    if not a.live: raise ValueError('run requires --live; setup never invokes the provider')
    if not a.model or not a.endpoint: raise ValueError('Explicit --model and --endpoint required; no hidden historical provider selection')
    u = urllib.parse.urlparse(a.endpoint)
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.query: raise ValueError('Use an HTTPS provider endpoint without credentials or query parameters')
    system = a.system
    q = Path(read(WORK / ('settings_' + system + '.json'))['qualification'])
    qualification_env(system, q)
    source, plan_sha = template(system, a.profile, a.scenario)
    spec, source_id = fresh_spec(system, source, a.model, a.endpoint)
    run = WORK / 'runs' / spec['run_id']
    run.mkdir(parents=True, exist_ok=False)
    write_new(run / 'source_spec_template.json', source)
    write_new(run / 'run_spec.json', spec)
    ident = {'version': '5.42.96', 'system': system, 'run_id': spec['run_id'], 'source_run_id': source_id,
             'source_plan_sha256': plan_sha, 'spec_sha256': sha(run / 'run_spec.json'),
             'qualification': str(q), 'qualification_sha256': sha(q), 'included_in_published_results': False,
             'engine_revision': read(engine(system) / 'reviewer96_identity.json')['checker_revision']}
    write_new(run / 'reviewer96_run.json', ident)
    return execute(run, ident)

def verify_review_bundle(view, run, state, state_path):
    """Verify the presentation actually submitted for this candidate."""
    view = Path(view).resolve()
    manifest = read(view / 'COMPLETE_MANIFEST.json')
    if manifest.get('status') != 'COMPILED':
        raise ValueError('Review presentation is not COMPILED; render it again before deciding')
    if manifest.get('run_id') != run.name:
        raise ValueError('Review presentation belongs to another run')
    identity = manifest.get('identity') or {}
    if identity.get('state_sha256') != sha(state_path):
        raise ValueError('Decision view is stale; regenerate the current dossier')
    if identity.get('formulation_sha256') != stable(state['formulation']):
        raise ValueError('Formulation binding differs')
    required = {'COMPLETE_DOSSIER.pdf', 'COMPLETE_DOSSIER.tex',
                'ORIGINAL_DOSSIER.md', 'ORIGINAL_REVIEW_CARD.md',
                'ORIGINAL_DECISION_TEMPLATE.json', 'compile_complete.log'}
    immutable = manifest.get('immutable_outputs')
    if not isinstance(immutable, dict) or not required.issubset(immutable):
        raise ValueError('Review immutable-file inventory is incomplete')
    for name, expected in immutable.items():
        if not isinstance(name, str) or not name or '/' in name or '\\' in name or ':' in name or name in ('.', '..'):
            raise ValueError('Unsafe review inventory path')
        path = view / name
        if path.is_symlink() or not path.is_file() or path.resolve().parent != view:
            raise ValueError('Review immutable file missing or linked: ' + name)
        if sha(path) != expected:
            raise ValueError('Review immutable file hash mismatch: ' + name)
    pdf = view / 'COMPLETE_DOSSIER.pdf'
    if not manifest.get('complete_pdf') or Path(manifest['complete_pdf']).resolve() != pdf:
        raise ValueError('Review PDF path differs from its bound inventory')
    if manifest.get('pdf_sha256') != sha(pdf) or not pdf.read_bytes().startswith(b'%PDF-'):
        raise ValueError('Compiled PDF identity differs')
    return manifest


def resume(a):
    if not a.live: raise ValueError('resume requires --live')
    run, ident = checked_run(a.run_dir)
    state = current_state(run)
    result = read(run / 'run_result.json')
    if result.get('status') in ('PASS', 'FAIL') or state.get('next_action') != 'await_hitl_review': raise ValueError('Only an active human-review pause may resume; terminal attempts remain preserved')
    if a.decision_file is None:
        from .questionnaire import saved_input
        a.decision_file = saved_input(run, 'decision')
    d = read(a.decision_file)
    if d.get('formulation_id') != run.name: raise ValueError('Decision belongs to another formulation/run')
    if d.get('expert_decision') not in ('APPROVED', 'NEEDS_REVISION', 'REJECTED'): raise ValueError('A genuine decision is required')
    for k in ('expert_name', 'reviewer_role', 'reviewed_at', 'attestation'):
        if not str(d.get(k, '')).strip(): raise ValueError('Missing reviewer field: ' + k)
    if d['expert_decision'] != 'APPROVED' and not any(d.get(k) for k in ('comments', 'issues', 'required_revisions')): raise ValueError('Revision/rejection requires feedback')
    # Bind to a review bundle generated for this exact current candidate, not an earlier revision.
    state_path = next((run / 'state').glob('*.json'))
    manifest = verify_review_bundle(a.decision_file.parent, run, state, state_path)
    sealed = run / ('decision_' + uuid.uuid4().hex + '.json')
    write_new(sealed, d)
    write_new(sealed.with_suffix('.binding.json'), {'decision_sha256': sha(sealed), 'state_sha256': sha(state_path), 'formulation_sha256': stable(state['formulation'])})
    if sha(state_path) != manifest['identity']['state_sha256']:
        raise ValueError('Run changed during decision submission; nothing resumed')
    return execute(run, ident, sealed)

def review(a):
    _, ident = checked_run(a.run_dir)
    with bound_engine(ident):
        return _review(a)


def _review(a):
    run, ident = checked_run(a.run_dir)
    if ident['system'] != 'M2': raise ValueError('Human review applies to M2')
    if current_state(run).get('next_action') == 'await_human_clarification':
        from .clarification import prepare
        return prepare(a)
    if current_state(run).get('next_action') == 'await_human_repair_feedback':
        from .continuation import feedback_view
        return feedback_view(a)
    script = ROOT / 'reviewer96/render.py'
    call([python_path(), script, '--engine', engine('M2'), '--run-dir', run, '--output-root', WORK / 'reviews' / ('presentation_' + uuid.uuid4().hex)] + (['--open'] if a.open else []), env=child_env('M2'))
    return {'status': 'REVIEW_RENDER_REQUEST_FINISHED', 'decision_submitted': False}

def fixture_bytes(name):
    path = 'experiments/assurance/' + name + '_manifest.json'
    row = next(r for r in read(ROOT / 'release/5.42.96/input_provenance.json')['files'] if r['path'] == path)
    raw = gzip.decompress((ROOT / (path + '.gz')).read_bytes())
    if hashlib.sha256(raw).hexdigest() != row['sha256']: raise ValueError('Fixture hash mismatch')
    return raw


def assurance(a):
    system = 'M2'
    verify_engine(system)
    out = WORK / 'assurance' / uuid.uuid4().hex
    out.mkdir(parents=True)
    for name, count_key, n in [('verifier', 'case_count', 90), ('firewall', 'fixture_count', 36)]:
        script = 'run_' + ('equation_firewall' if name == 'firewall' else 'verifier') + '_challenge_5_42_0.py'
        fixture = out / (name + '_manifest.json')
        fixture.write_bytes(fixture_bytes(name))
        call([python_path(), engine(system) / 'scripts' / script, '--manifest', fixture, '--output', out / (name + '.json')], env=child_env(system), cwd=engine(system))
        r = read(out / (name + '.json'))
        if r[count_key] != n or r['correct_count'] != n or r.get('processing_errors', 0): raise ValueError('Assurance suite failed: ' + name)
    return {'status': 'PASS', 'verifier_cases': 90, 'firewall_cases': 36, 'provider_calls': 0, 'solver_runs': 0, 'output': str(out)}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    sub.add_parser('fetch-evidence')
    sub.add_parser('offline')
    sub.add_parser('assurance')
    sub.add_parser('compatibility')
    sub.add_parser('export-qualification')
    report_p = sub.add_parser('report', help='Generate a read-only final PDF and numerical exports from a completed run')
    report_p.add_argument('--run-dir', type=Path, required=True)
    report_p.add_argument('--open', action='store_true')
    report_p.add_argument('--pdf-engine', choices=('docker', 'local'), default='docker')
    decide_p = sub.add_parser('decide', help='Interactive human review; finds the dossier and saves JSON automatically')
    decide_p.add_argument('--run-dir', type=Path)
    decide_p.add_argument('--open', action='store_true')
    clarify_p = sub.add_parser('clarify', help='Prepare or submit bound M2 problem clarification; never formulation approval')
    clarify_p.add_argument('--run-dir', type=Path, required=True)
    clarify_p.add_argument('--clarification-file', type=Path)
    clarify_p.add_argument('--live', action='store_true')
    for name in ('feedback', 'recover'):
        extra = sub.add_parser(name)
        extra.add_argument('--run-dir', type=Path, required=True)
        extra.add_argument('--live', action='store_true')
        if name == 'feedback': extra.add_argument('--feedback-file', type=Path)
        else: extra.add_argument('--use-current-qualification', action='store_true')
    setup_p = sub.add_parser('setup'); setup_p.add_argument('--system', choices=SYSTEMS, required=True); setup_p.add_argument('--offline', action='store_true')
    start_p = sub.add_parser('run'); start_p.add_argument('--system', choices=SYSTEMS, required=True)
    start_p.add_argument('--profile', default='MH1', choices=['MH'+str(i) for i in range(1,19)])
    start_p.add_argument('--scenario', default='standard', choices=['standard', 'hub_failure', 'route_blockage'])
    start_p.add_argument('--model', required=True); start_p.add_argument('--endpoint', required=True); start_p.add_argument('--live', action='store_true')
    for name in ('review', 'resume', 'status'):
        s = sub.add_parser(name); s.add_argument('--run-dir', type=Path, required=True)
        if name == 'review': s.add_argument('--open', action='store_true')
        if name == 'resume': s.add_argument('--decision-file', type=Path); s.add_argument('--live', action='store_true')
    a = p.parse_args(argv)
    try:
        if a.action == 'offline':
            from hlrd_safe.reproduction import reproduce
            result = reproduce(WORK / 'analysis' / uuid.uuid4().hex)
        elif a.action == 'fetch-evidence': result = fetch_evidence()
        elif a.action == 'setup': result = setup(a)
        elif a.action == 'run': result = start(a)
        elif a.action == 'decide':
            from .questionnaire import questionnaire
            result = questionnaire(a)
        elif a.action == 'review': result = review(a)
        elif a.action == 'resume': result = resume(a)
        elif a.action == 'compatibility':
            from .compatibility import replay
            output = WORK / 'compatibility' / (uuid.uuid4().hex + '.json')
            report = replay(output)
            result = {k: v for k, v in report.items() if k != 'records'}
            result['output'] = str(output)
        elif a.action == 'export-qualification':
            from .qualification_export import export
            result = export()
        elif a.action == 'report':
            from .final_report import generate
            result = generate(a.run_dir, pdf_engine=a.pdf_engine, open_view=a.open)
        elif a.action == 'assurance': result = assurance(a)
        elif a.action == 'clarify':
            from .clarification import clarify
            result = clarify(a)
        elif a.action in ('feedback', 'recover'):
            from . import continuation
            result = getattr(continuation, a.action)(a)
        else:
            run, ident = checked_run(a.run_dir); result = read(run / 'run_result.json')
        if a.action in ('run', 'resume', 'feedback', 'recover', 'clarify') and result.get('status') in ('PASS', 'FAIL') and result.get('run_directory'):
            result['report_command'] = 'python reviewer.py report --run-dir ' + json.dumps(result['run_directory']) + ' --open'
            try:
                from .final_report import generate
                result['final_report'] = generate(Path(result['run_directory']))
            except Exception as report_error:
                # A reporting problem cannot rewrite a scientific PASS/FAIL result.
                result['final_report'] = {'status': 'UNAVAILABLE', 'reason': str(report_error), 'run_outcome_unchanged': True}
        print(json.dumps(result, indent=2, default=str)); return 0
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as e:
        print(json.dumps({'status': 'BLOCKED', 'reason': str(e)}), file=sys.stderr); return 2
