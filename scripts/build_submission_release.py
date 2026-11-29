"""Build and verify versioned submission bundles from an approved Git commit."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TAG = 'v0.1.0'
# These are release administration, not scientific engines or result records.
RELEASE_PATHS = {
    '.github/workflows/reviewer96.yml', 'CITATION.cff', 'README.md',
    'docs/STATUS.md', 'docs/PUBLICATION_STATUS.md', 'docs/DATA_AND_PROTOCOL.md',
    'docs/EVIDENCE_RIGHTS.md', 'release/phase1-freeze/README.md',
    'release/phase1-freeze/RELEASE_CHECKLIST.md',
    'release/phase1-freeze/author_decisions.json', 'release/phase1-freeze/manifest.json',
    'release/v0.1.0/RELEASE_NOTES.md', 'scripts/verify_phase1_freeze.py',
    'scripts/build_submission_release.py', 'scripts/publish_submission_release.py',
    'tests/test_freeze_package.py', 'tests/test_submission_release.py',
}


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], check=True,
                          capture_output=True).stdout


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def approved(root):
    m = json.loads((root/'release/phase1-freeze/manifest.json').read_text())
    d = json.loads((root/m['decision_register']).read_text())['decisions']
    final = next(x for x in d if x['id'] == 'final_freeze')
    if (m['status'] != 'FROZEN' or m['final_tag'] != TAG
            or any(x['status'] != 'APPROVED' or x['approved_value'] is None for x in d)
            or not all(final.get(k) is True for k in
                       ('merge_authorized', 'tagging_authorized', 'publication_authorized'))):
        raise ValueError('FINAL_RELEASE_NOT_AUTHORIZED')
    changed = git(root, 'diff', '--name-only', m['reviewed_implementation_commit'], 'HEAD').decode().splitlines()
    if set(changed) - RELEASE_PATHS:
        raise ValueError('NON_RELEASE_CHANGE_AFTER_REVIEW:' + ','.join(sorted(set(changed)-RELEASE_PATHS)))
    return m


def source_inventory(root):
    rows = []
    for record in git(root, 'ls-tree', '-r', '-z', 'HEAD').split(b'\0'):
        if not record:
            continue
        header, name = record.split(b'\t', 1)
        mode, kind, blob = header.decode().split()
        if mode not in ('100644', '100755') or kind != 'blob':
            raise ValueError('UNSUPPORTED_SOURCE_ENTRY')
        raw = git(root, 'cat-file', 'blob', blob)
        rows.append(dict(path=name.decode(), size_bytes=len(raw), sha256=sha(raw), git_blob_sha=blob))
    return rows


def verify_bundle(path, manifest, complete=False):
    prefix = manifest['archive_prefix']
    expected = {prefix+r['path']: r for r in manifest['source_files']}
    evidence_name = prefix+'artifacts/published-evidence.zip'
    with zipfile.ZipFile(path) as z:
        names = [i.filename for i in z.infolist() if not i.is_dir()]
        wanted = set(expected) | ({evidence_name} if complete else set())
        if len(names) != len(set(names)) or set(names) != wanted or z.testzip() is not None:
            raise ValueError('BUNDLE_INVENTORY_OR_CRC_MISMATCH')
        for name, row in expected.items():
            raw = z.read(name)
            if len(raw) != row['size_bytes'] or sha(raw) != row['sha256']:
                raise ValueError('BUNDLE_SOURCE_BYTES_DIFFER:'+row['path'])
        if complete:
            raw = z.read(evidence_name)
            if len(raw) != manifest['evidence']['size_bytes'] or sha(raw) != manifest['evidence']['sha256']:
                raise ValueError('BUNDLE_EVIDENCE_BYTES_DIFFER')


def build(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    m = approved(root)
    evidence = root/'artifacts/published-evidence.zip'
    asset = json.loads((root/'artifacts/asset.json').read_text())
    raw = evidence.read_bytes()
    if len(raw) != asset['size_bytes'] or sha(raw) != asset['sha256']:
        raise ValueError('EVIDENCE_ASSET_CHANGED')
    output.mkdir(parents=True, exist_ok=False)
    commit = git(root, 'rev-parse', 'HEAD').decode().strip()
    prefix = 'HLRD-SAFE-v0.1.0/'
    source = output/'HLRD_SAFE_v0.1.0_Source.zip'
    complete = output/'HLRD_SAFE_v0.1.0_Complete.zip'
    subprocess.run(['git', '-C', str(root), 'archive', '--format=zip', '--prefix='+prefix,
                    '--output='+str(source), 'HEAD'], check=True)
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(complete, 'w', zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            dst.writestr(item, src.read(item.filename))
        dst.write(evidence, prefix+'artifacts/published-evidence.zip', compress_type=zipfile.ZIP_STORED)
    manifest = dict(schema_version=1, release_tag=TAG, source_commit=commit,
                    source_tree=git(root, 'rev-parse', 'HEAD^{tree}').decode().strip(),
                    reviewed_implementation_commit=m['reviewed_implementation_commit'],
                    archive_prefix=prefix, source_files=source_inventory(root),
                    evidence=dict(name='published-evidence.zip', size_bytes=len(raw), sha256=sha(raw)),
                    qualification='Offline CI and retained-evidence replay; documented Mac live scope remains separate.',
                    files=[])
    for path, full in ((source, False), (complete, True)):
        verify_bundle(path, manifest, full)
        digest = sha(path.read_bytes())
        manifest['files'].append(dict(name=path.name, size_bytes=path.stat().st_size, sha256=digest))
        path.with_suffix('.zip.sha256').write_text(digest+'  '+path.name+'\n')
    body = json.dumps(manifest, indent=2)+'\n'
    (output/'RELEASE_MANIFEST.json').write_text(body)
    (output/'RELEASE_MANIFEST.json.sha256').write_text(sha(body.encode())+'  RELEASE_MANIFEST.json\n')
    (output/'BUILD_IDENTITY.json').write_text(json.dumps(dict(source_commit=commit,
        release_tag=TAG, source_files=len(manifest['source_files']), files=manifest['files']), indent=2)+'\n')
    return manifest


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repository', type=Path, default=ROOT)
    p.add_argument('--output', type=Path, required=True)
    a=p.parse_args()
    report=build(a.repository, a.output)
    print(json.dumps({k: report[k] for k in ('release_tag','source_commit','files')}, indent=2))
