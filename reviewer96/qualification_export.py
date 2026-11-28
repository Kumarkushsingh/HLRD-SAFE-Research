"""Export allowlisted fresh-run evidence; never upload or alter results."""
import hashlib
import json
from pathlib import Path
import uuid
import zipfile
from . import launcher as l

SECRET_KEYS = {'api_key', 'openai_api_key', 'access_token', 'password', 'wlssecret',
               'wlsaccessid', 'authorization', 'provider_api_key'}


def check_json(raw, name):
    value = json.loads(raw)

    def walk(obj):
        if isinstance(obj, dict):
            for key, item in obj.items():
                if str(key).lower() in SECRET_KEYS and item:
                    raise ValueError('Credential-bearing field refused in ' + name)
                walk(item)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)
    walk(value)


def export():
    target = l.WORK / 'qualification_exports' / uuid.uuid4().hex
    selected = {}
    records = []

    def add(path, logical):
        path = Path(path)
        if (path.is_symlink() or not path.is_file() or l.WORK.resolve() not in path.resolve().parents
                or any(parent.is_symlink() for parent in path.parents)):
            raise ValueError('Missing or linked qualification evidence: ' + logical)
        raw = path.read_bytes()
        if path.suffix == '.json':
            check_json(raw, logical)
        if logical in selected and selected[logical] != raw:
            raise ValueError('Conflicting qualification evidence path')
        selected[logical] = raw

    runs = sorted((l.WORK / 'runs').glob('reviewer96_*'))
    for candidate in runs:
        if not candidate.is_dir() or not (candidate / 'run_result.json').is_file():
            continue
        run, ident = l.checked_run(candidate)
        result = l.read(run / 'run_result.json')
        if result.get('status') not in ('PASS', 'FAIL'):
            continue
        base = 'runs/' + run.name + '/'
        for name in ('reviewer96_run.json', 'run_spec.json', 'source_spec_template.json', 'run_result.json',
                     'active_qualification.json', 'questionnaire_ready.json'):
            if (run / name).exists():
                add(run / name, base + name)
        for folder in ('state', 'qualification_bindings', 'questionnaire_records'):
            for path in (run / folder).glob('*.json'):
                add(path, base + folder + '/' + path.name)
        for path in (run / 'artifacts').rglob('*'):
            if not path.is_file():
                continue
            name = path.name.lower()
            is_report = path.suffix == '.json' and any(term in name for term in ('validation', 'semantic', 'structural', 'metrics', 'repair_record', 'repair_progress', 'candidate_diff'))
            is_codegen = (path.name in ('generated_solver.py', 'codegen_manifest.json', 'variable_constraint_map.json')
                or (path.suffix == '.py' and name.endswith('_generated_solver.py'))
                or (path.suffix == '.json' and name.endswith(('_variable_constraint_map.json', '_codegen_manifest.json'))))
            is_numerical = path.suffix == '.json' and (path.name in ('solution.json', 'solution_result.json', 'solver_result.json', 'result.json', 'execution_report.json', 'container_result.json')
                or 'solver_context' in name or 'verified_instance_context' in name)
            if is_report or is_codegen or is_numerical:
                add(path, base + path.relative_to(run).as_posix())
        # Keep all saved repair candidates/materializations; report absent references
        # without creating or regenerating any source file.
        referenced = set()
        def find_sources(value):
            if isinstance(value, dict):
                for item in value.values(): find_sources(item)
            elif isinstance(value, list):
                for item in value: find_sources(item)
            elif isinstance(value, str) and value.endswith('.py'):
                parts = Path(value).parts
                if run.name in parts:
                    relative = Path(*parts[parts.index(run.name) + 1:])
                    if not relative.is_absolute() and '..' not in relative.parts:
                        referenced.add(relative.as_posix())
        find_sources(result)
        for state_file in (run / 'state').glob('*.json'):
            find_sources(l.read(state_file))
        for relative in sorted(referenced):
            source = run / relative
            if source.is_file():
                if run.resolve() not in source.resolve().parents:
                    raise ValueError('Candidate reference escapes its run')
                add(source, base + relative)
        source_inventory = {
            'available': [{'path': name[len(base):], 'sha256': hashlib.sha256(raw).hexdigest()}
                          for name, raw in sorted(selected.items())
                          if name.startswith(base) and name.endswith('.py')],
            'missing_referenced_sources': sorted(relative for relative in referenced if base + relative not in selected),
            'source_regenerated': False,
        }
        review_count = 0
        for name in ('COMPLETE_MANIFEST.json', 'FEEDBACK_MANIFEST.json'):
            for path in (l.WORK / 'reviews').rglob(name):
                if l.read(path).get('run_id') != run.name:
                    continue
                manifest = l.read(path)
                relative = path.parent.relative_to(l.WORK / 'reviews').as_posix()
                prefix = 'reviews/' + relative + '/'
                add(path, prefix + path.name)
                for filename, digest in (manifest.get('immutable_outputs') or {}).items():
                    if not isinstance(filename, str) or Path(filename).name != filename or '\\' in filename or ':' in filename:
                        raise ValueError('Unsafe review inventory')
                    evidence = path.parent / filename
                    if l.sha(evidence) != digest:
                        raise ValueError('Review evidence changed: ' + filename)
                    add(evidence, prefix + filename)
                for pattern in ('SAVED_DECISION_*.json', 'SAVED_FEEDBACK_*.json'):
                    for decision in path.parent.glob(pattern):
                        add(decision, prefix + decision.name)
                review_count += 1
        from .qualification_clarification import collect_clarification, collect_reports
        clarification_inventory = collect_clarification(run, add)
        report_inventory = collect_reports(run, add)
        qualifications = [{'path': ident['qualification'], 'sha256': ident['qualification_sha256']}]
        for path in (run / 'qualification_bindings').glob('*.json'):
            qualifications.append(l.read(path)['to_qualification'])
        qrecords = []
        for binding in qualifications:
            path = Path(binding['path']).resolve()
            qroot = (l.WORK / 'qualifications').resolve()
            if qroot not in path.parents:
                raise ValueError('Qualification report lies outside the qualification folder')
            available = path.is_file()
            if available:
                if l.sha(path) != binding['sha256']:
                    raise ValueError('Qualification report changed')
                prefix = 'qualifications/' + binding['sha256'] + '/'
                add(path, prefix + 'backend_qualification.json')
                # Source identities only: licence files, environments and logs are never selected.
                if (path.parent / 'source_manifest.json').is_file():
                    add(path.parent / 'source_manifest.json', prefix + 'source_manifest.json')
            qrecords.append({'sha256': binding['sha256'], 'available': available})
        records.append({'run_id': run.name, 'system': ident['system'], 'status': result.get('status'),
                        'validated_feasible': result.get('validated_feasible'),
                        'failure_classification': result.get('failure_classification'),
                        'run_result_sha256': hashlib.sha256(selected[base + 'run_result.json']).hexdigest(),
                        'run_spec_sha256': ident['spec_sha256'], 'review_bundles': review_count,
                        'qualification_reports': qrecords, 'candidate_source_inventory': source_inventory,
                        'clarification_inventory': clarification_inventory, 'final_report_inventory': report_inventory,
                        'included_in_published_results': False})
    if not records:
        raise ValueError('No completed fresh reviewer runs available to export')
    manifest = {'scope': 'fresh local qualification evidence, separate from published campaign',
                'records': records, 'files': [{'path': name, 'sha256': hashlib.sha256(raw).hexdigest(),
                                               'bytes': len(raw)} for name, raw in sorted(selected.items())],
                'excluded': ['credentials', 'licence files', 'environment files', 'invocation logs', 'standalone raw provider payload files'],
                'provider_calls': 0, 'solver_runs': 0, 'historical_results_modified': False}
    target.mkdir(parents=True)
    output = target / 'HLRD_SAFE_Local_Qualification.zip'
    with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, raw in sorted(selected.items()):
            archive.writestr(name, raw)
        archive.writestr('QUALIFICATION_INDEX.json', json.dumps(manifest, indent=2))
    return {'status': 'EXPORTED', 'output': str(output), 'runs': len(records),
            'sha256': l.sha(output), 'provider_calls': 0, 'solver_runs': 0}
