"""Append-only active qualification bindings, separate from the original run identity.

The active pointer must match the last event of a verified append-only chain.
An absent/mismatched pointer with retained history blocks continuation rather
than reverting to the original worker. Retired reports retain their digests.
"""
import copy
import datetime as dt
import os
from pathlib import Path
import tempfile

from . import launcher as l

VERSION = 'reviewer96_active_qualification_v1'


def binding(path, digest):
    if not isinstance(path, (str, Path)) or not str(path).strip():
        raise ValueError('Invalid qualification path')
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError('Invalid qualification digest')
    return {'path': str(Path(path).expanduser().resolve()), 'sha256': digest}


def history(run, ident):
    """Validate the complete chain without requiring retired reports to be usable."""
    run = Path(run)
    identity_path = run / 'reviewer96_run.json'
    if l.read(identity_path) != ident:
        raise ValueError('Qualification binding requires the original saved run identity')
    original = binding(ident['qualification'], ident['qualification_sha256'])
    identity_sha = l.sha(identity_path)
    directory = run / 'qualification_bindings'
    if directory.exists() and not directory.is_dir():
        raise ValueError('Qualification history is not a directory')
    if directory.is_symlink():
        raise ValueError('Linked qualification history refused')
    paths = sorted(directory.glob('*.json')) if directory.exists() else []
    current, previous = original, None
    for sequence, path in enumerate(paths, 1):
        if path.name != f'{sequence:08d}.json' or path.is_symlink():
            raise ValueError('Qualification binding history is incomplete or linked')
        event = l.read(path)
        body = dict(event)
        recorded = body.pop('binding_sha256', None)
        if not recorded or l.stable(body) != recorded:
            raise ValueError('Qualification binding history hash mismatch')
        if (body.get('version') != VERSION or body.get('run_id') != ident['run_id']
                or body.get('original_run_identity_sha256') != identity_sha
                or body.get('sequence') != sequence
                or body.get('previous_binding_sha256') != previous
                or body.get('from_qualification') != current):
            raise ValueError('Qualification binding history linkage mismatch')
        target = body.get('to_qualification') or {}
        current = binding(target.get('path', ''), target.get('sha256'))
        if current != target:
            raise ValueError('Qualification binding path is not canonical')
        previous = recorded
    head_path = run / 'active_qualification.json'
    if paths:
        expected = {'version': VERSION, 'run_id': ident['run_id'],
                    'original_run_identity_sha256': identity_sha,
                    'sequence': len(paths), 'binding_sha256': previous,
                    'qualification': current}
        if head_path.is_symlink() or not head_path.is_file() or l.read(head_path) != expected:
            raise ValueError('Active qualification pointer/history mismatch; no fallback')
    elif head_path.exists() or head_path.is_symlink():
        raise ValueError('Active qualification history is missing; no fallback')
    return current, previous, len(paths), identity_sha


def effective_identity(run, ident):
    """Resolve every invocation through the active chain, never through settings."""
    if (Path(run) / '.qualification-binding.lock').exists():
        raise ValueError('Qualification binding update is in progress; inspect a retained lock after an interruption')
    active, tail, _, _ = history(run, ident)
    path = Path(active['path'])
    if not path.is_file() or l.sha(path) != active['sha256']:
        raise ValueError('Active qualification is missing or changed; explicit requalification is required; no fallback')
    invocation = copy.deepcopy(ident)
    invocation.update(qualification=active['path'], qualification_sha256=active['sha256'])
    if tail:
        invocation['active_qualification_binding_sha256'] = tail
    return invocation


def promote(run, ident, qualification, *, reason):
    """Validate a replacement first, then atomically publish an immutable event.

    A crash before publication retains a temporary file/lock for inspection; a
    publication records a new active binding even if the following provider
    invocation fails or pauses. Pointer/history mismatch after partial writes
    blocks further invocation. No original run identity is rewritten.
    """
    run = Path(run)
    lock = run / '.qualification-binding.lock'
    with lock.open('x', encoding='utf-8') as f:
        f.write(str(os.getpid()))
    pending = None
    try:
        current, previous, length, identity_sha = history(run, ident)
        q = Path(qualification).expanduser().resolve()
        target = binding(q, l.sha(q))
        # The existing engine checks qualification integrity, status, source,
        # data and dependency bindings before we publish it for later calls.
        with l.bound_engine(ident):
            l.qualification_env(ident['system'], q)
        if l.sha(q) != target['sha256']:
            raise ValueError('Replacement qualification changed during validation')
        if current == target:
            return {'status': 'UNCHANGED', 'qualification': current,
                    'binding_sha256': previous, 'sequence': length}
        body = {'version': VERSION, 'run_id': ident['run_id'],
                'original_run_identity_sha256': identity_sha,
                'sequence': length + 1, 'previous_binding_sha256': previous,
                'from_qualification': current, 'to_qualification': target,
                'reason': reason, 'recorded_at': dt.datetime.now(dt.timezone.utc).isoformat()}
        event = dict(body, binding_sha256=l.stable(body))
        directory = run / 'qualification_bindings'
        directory.mkdir(exist_ok=True)
        fd, raw = tempfile.mkstemp(prefix='.pending-', suffix='.tmp', dir=directory)
        pending = Path(raw)
        import json
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(event, f, indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        destination = directory / f'{length + 1:08d}.json'
        if destination.exists():
            raise ValueError('Qualification history changed concurrently')
        if l.sha(run / 'reviewer96_run.json') != identity_sha or l.sha(q) != target['sha256']:
            raise ValueError('Run identity or replacement report changed during promotion')
        os.replace(pending, destination)
        pending = None
        head = {'version': VERSION, 'run_id': ident['run_id'],
                'original_run_identity_sha256': identity_sha, 'sequence': length + 1,
                'binding_sha256': event['binding_sha256'], 'qualification': target}
        fd, raw = tempfile.mkstemp(prefix='.qualification-head-', suffix='.tmp', dir=run)
        pending = Path(raw)
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(head, f, indent=2)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(pending, run / 'active_qualification.json')
        pending = None
        history(run, ident)
        return {'status': 'PROMOTED', 'qualification': target,
                'binding_sha256': event['binding_sha256'], 'sequence': length + 1}
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)
