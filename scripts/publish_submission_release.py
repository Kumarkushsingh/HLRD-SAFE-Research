"""Publish only the approved, CI-verified v0.1.0 bundles from main."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from build_submission_release import approved, verify_bundle, TAG


def command(*args):
    return subprocess.run(list(args), check=True, capture_output=True, text=True).stdout


def main():
    root=Path.cwd()
    if os.environ.get('GITHUB_REF') != 'refs/heads/main' or os.environ.get('GITHUB_EVENT_NAME') != 'push':
        raise ValueError('RELEASE_ONLY_FROM_MAIN_PUSH')
    approved(root)
    repo=os.environ['GITHUB_REPOSITORY']
    commit=command('git','rev-parse','HEAD').strip()
    folder=root/'release-bundles'
    manifest=json.loads((folder/'RELEASE_MANIFEST.json').read_text())
    if manifest['release_tag']!=TAG or manifest['source_commit']!=commit:
        raise ValueError('CI_BUNDLES_DO_NOT_MATCH_RELEASE_COMMIT')
    for row in manifest['files']:
        path=folder/row['name']
        if path.stat().st_size!=row['size_bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('CI_BUNDLE_HASH_MISMATCH')
        verify_bundle(path,manifest,'Complete' in path.name)
    # Never replace an existing tag. A retried job may reuse only the same target.
    remote=command('git','ls-remote','--tags','origin','refs/tags/'+TAG).strip()
    if remote:
        if remote.split()[0]!=commit:raise ValueError('EXISTING_TAG_HAS_DIFFERENT_TARGET')
        command('git','fetch','origin','refs/tags/'+TAG+':refs/tags/'+TAG)
    else:
        command('git','tag',TAG,commit)
        command('git','push','origin','refs/tags/'+TAG)
    command('python','scripts/verify_phase1_freeze.py','--require-final')
    existing=subprocess.run(['gh','release','view',TAG,'--repo',repo,'--json','isDraft'],capture_output=True,text=True)
    if existing.returncode:
        command('gh','release','create',TAG,'--repo',repo,'--verify-tag','--draft',
                '--title','HLRD-SAFE v0.1.0','--notes-file','release/v0.1.0/RELEASE_NOTES.md')
    release=json.loads(command('gh','api','repos/'+repo+'/releases/tags/'+TAG))
    assets={x['name']:x for x in release['assets']}
    for path in sorted(folder.iterdir()):
        if not path.is_file():continue
        digest='sha256:'+hashlib.sha256(path.read_bytes()).hexdigest()
        if path.name in assets:
            if assets[path.name].get('digest')!=digest or assets[path.name]['size']!=path.stat().st_size:
                raise ValueError('EXISTING_RELEASE_ASSET_DIFFERS:'+path.name)
        else:
            if not release['draft']:raise ValueError('PUBLISHED_RELEASE_MISSING_ASSET')
            command('gh','release','upload',TAG,str(path),'--repo',repo)
    release=json.loads(command('gh','api','repos/'+repo+'/releases/tags/'+TAG))
    assets={x['name']:x for x in release['assets']}
    for path in folder.iterdir():
        if path.is_file() and (assets[path.name].get('digest')!='sha256:'+hashlib.sha256(path.read_bytes()).hexdigest()
                or assets[path.name]['size']!=path.stat().st_size):
            raise ValueError('UPLOADED_RELEASE_ASSET_NOT_VERIFIED')
    if release['draft']:
        command('gh','release','edit',TAG,'--repo',repo,'--draft=false','--latest')
    print(json.dumps(dict(release_tag=TAG,source_commit=commit,assets=len(assets),url=release['html_url'])))


if __name__=='__main__':main()
