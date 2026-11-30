"""Build an exact, verified maintenance candidate; never create tags or publish."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile
from build_submission_release import git, source_inventory, verify_bundle

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'release/v0.1.1/CANDIDATE.json'
ALLOWED = {
    'README.md', 'CITATION.cff', 'pyproject.toml', 'docs/ARCHITECTURE.md',
    'docs/STATUS.md', 'docs/PAPER_REPRODUCTION.md', 'figures/README.md',
    'figures/figure4_framework.pdf', 'figures/framework_manifest.json',
    'release/v0.1.1/CANDIDATE.json', 'release/v0.1.1/RELEASE_NOTES.md',
    'release/phase1-freeze/manifest.json', 'scripts/verify_phase1_freeze.py',
    'scripts/check_release_target.py',
    'scripts/build_maintenance_release.py', 'scripts/prepare_maintenance_release.py',
    '.github/workflows/reviewer96.yml', 'tests/test_freeze_package.py',
    'tests/test_maintenance_release.py',
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def validate_candidate(config):
    if (config.get('status') != 'PREPARED' or config.get('preparation_authorized') is not True
            or config.get('tagging_authorized') is not False
            or config.get('publication_authorized') is not False
            or not re.fullmatch(r'\d+\.\d+\.\d+', config.get('version', ''))
            or config.get('tag') != 'v' + config['version']
            or not re.fullmatch('[0-9a-f]{40}', config.get('reviewed_base_commit', ''))):
        raise ValueError('INVALID_MAINTENANCE_CANDIDATE')


def validate_scope(changed):
    extra = set(changed) - ALLOWED
    if extra:
        raise ValueError('UNREVIEWED_MAINTENANCE_CHANGE:' + ','.join(sorted(extra)))


def build(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    config = json.loads((root / CONFIG).read_text(encoding='utf-8'))
    validate_candidate(config)
    version, tag = config['version'], config['tag']
    if (f'version = "{version}"' not in (root/'pyproject.toml').read_text(encoding='utf-8')
            or f'version: {version}\n' not in (root/'CITATION.cff').read_text(encoding='utf-8')):
        raise ValueError('CANDIDATE_VERSION_METADATA_MISMATCH')
    changed = git(root, 'diff', '--name-only', config['reviewed_base_commit'], 'HEAD').decode().splitlines()
    validate_scope(changed)
    subprocess.run(['python', str(root/'scripts/verify_phase1_freeze.py'), '--repository', str(root)],
                   check=True, capture_output=True)
    # Read source only from the committed tree; a dirty tracked checkout is rejected.
    if git(root, 'diff', '--name-only', 'HEAD').strip():
        raise ValueError('DIRTY_MAINTENANCE_CHECKOUT')
    evidence = root/'artifacts/published-evidence.zip'
    asset = json.loads((root/'artifacts/asset.json').read_text(encoding='utf-8'))
    raw = evidence.read_bytes()
    if len(raw) != asset['size_bytes'] or sha(raw) != asset['sha256']:
        raise ValueError('EVIDENCE_ASSET_CHANGED')
    framework = root/config['framework_asset']
    if sha(framework.read_bytes()) != config['framework_sha256']:
        raise ValueError('FRAMEWORK_IDENTITY_CHANGED')
    output.mkdir(parents=True, exist_ok=False)
    commit = git(root, 'rev-parse', 'HEAD').decode().strip()
    prefix = f'HLRD-SAFE-{tag}/'
    source = output/f'HLRD_SAFE_{tag}_Source.zip'
    complete = output/f'HLRD_SAFE_{tag}_Complete.zip'
    subprocess.run(['git','-C',str(root),'archive','--format=zip','--prefix='+prefix,
                    '--output='+str(source),'HEAD'],check=True)
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(complete,'w',zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            dst.writestr(item,src.read(item.filename))
        info=zipfile.ZipInfo(prefix+'artifacts/published-evidence.zip',date_time=src.infolist()[0].date_time)
        info.external_attr=0o100644 << 16
        info.compress_type=zipfile.ZIP_STORED
        dst.writestr(info,raw)
    manifest = dict(schema_version=1,release_tag=tag,release_state='DRAFT_CANDIDATE',
                    source_commit=commit,source_tree=git(root,'rev-parse','HEAD^{tree}').decode().strip(),
                    reviewed_base_commit=config['reviewed_base_commit'],archive_prefix=prefix,
                    source_files=source_inventory(root),framework=dict(path=config['framework_asset'],sha256=config['framework_sha256']),
                    evidence=dict(name='published-evidence.zip',size_bytes=len(raw),sha256=sha(raw)),
                    qualification='Offline CI and saved-evidence replay; documented Mac live scope unchanged.',files=[])
    for path,full in ((source,False),(complete,True)):
        verify_bundle(path,manifest,full)
        h=sha(path.read_bytes())
        manifest['files'].append(dict(name=path.name,size_bytes=path.stat().st_size,sha256=h))
        path.with_suffix('.zip.sha256').write_text(h+'  '+path.name+'\n')
    body=json.dumps(manifest,indent=2)+'\n'
    (output/'RELEASE_MANIFEST.json').write_text(body)
    (output/'RELEASE_MANIFEST.json.sha256').write_text(sha(body.encode())+'  RELEASE_MANIFEST.json\n')
    (output/'BUILD_IDENTITY.json').write_text(json.dumps(dict(source_commit=commit,release_tag=tag,
        release_state='DRAFT_CANDIDATE',source_files=len(manifest['source_files']),files=manifest['files']),indent=2)+'\n')
    return manifest


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository',type=Path,default=ROOT)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=build(args.repository,args.output)
    print(json.dumps({k:result[k] for k in ('release_tag','source_commit','files')},indent=2))
