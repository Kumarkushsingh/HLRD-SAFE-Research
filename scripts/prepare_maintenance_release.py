"""Save verified CI bundles as a draft release; never publish or move an existing tag."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import quote
from urllib.request import Request, urlopen
from build_maintenance_release import CONFIG, validate_candidate
from build_submission_release import verify_bundle


def command(*args):
    return subprocess.run(list(args),check=True,capture_output=True,text=True).stdout


def find_release(repo, tag):
    # Drafts without a published Git tag are available in this authenticated list.
    pages=json.loads(command('gh','api','--paginate','--slurp',f'repos/{repo}/releases?per_page=100'))
    matches=[r for page in pages for r in page if r['tag_name']==tag]
    if len(matches)>1:raise ValueError('DUPLICATE_RELEASE_TAG')
    return matches[0] if matches else None


def can_retarget_empty_draft(release, ancestor):
    return release.get('draft') is True and not release.get('assets') and ancestor


def upload_asset(repo, release, path):
    if release.get('draft') is not True:
        raise ValueError('UPLOAD_REQUIRES_DRAFT')
    endpoint=f'https://uploads.github.com/repos/{repo}/releases/{release["id"]}/assets'
    url=endpoint+'?name='+quote(path.name,safe='')
    request=Request(url,data=path.read_bytes(),method='POST',headers={
        'Authorization':'Bearer '+os.environ['GH_TOKEN'],
        'Content-Type':'application/octet-stream',
        'Accept':'application/vnd.github+json',
        'X-GitHub-Api-Version':'2022-11-28',
    })
    with urlopen(request,timeout=300) as response:
        return json.load(response)


def main():
    if os.environ.get('GITHUB_REF')!='refs/heads/main' or os.environ.get('GITHUB_EVENT_NAME')!='push':
        raise ValueError('DRAFT_ONLY_FROM_MAIN_PUSH')
    root=Path.cwd();config=json.loads((root/CONFIG).read_text(encoding='utf-8'));validate_candidate(config)
    repo=os.environ['GITHUB_REPOSITORY'];tag=config['tag']
    commit=command('git','rev-parse','HEAD').strip();folder=root/'maintenance-bundles'
    manifest=json.loads((folder/'RELEASE_MANIFEST.json').read_text(encoding='utf-8'))
    if manifest['source_commit']!=commit or manifest['release_tag']!=tag:
        raise ValueError('DRAFT_BUNDLES_COMMIT_MISMATCH')
    for row in manifest['files']:
        path=folder/row['name']
        if path.stat().st_size!=row['size_bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('DRAFT_BUNDLE_BYTES_DIFFER')
        verify_bundle(path,manifest,'Complete' in path.name)
    # No tag is created here. The draft stores its intended commit for later review.
    notes=(root/config['notes']).read_text(encoding='utf-8')+'\n\n## Exact candidate\n\nCommit: `'+commit+'`.\n\n'
    notes+='| Asset | SHA-256 |\n|---|---|\n'
    notes+=''.join('| '+r['name']+' | `'+r['sha256']+'` |\n' for r in manifest['files'])
    notes+='\nThe attached RELEASE_MANIFEST.json identifies every source file and the unchanged evidence archive.\n'
    release=find_release(repo,tag)
    if release:
        if not release['draft']:
            print(json.dumps(dict(status='PUBLISHED_RELEASE_PRESERVED',release_tag=tag)))
            return
        if release['target_commitish']!=commit:
            ancestor=subprocess.run(['git','merge-base','--is-ancestor',release['target_commitish'],commit],
                                    capture_output=True).returncode==0
            if not can_retarget_empty_draft(release,ancestor):
                raise ValueError('EXISTING_RELEASE_NOT_THIS_DRAFT')
            # Recover an interrupted preparation only while the draft has no assets.
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'draft.json'
                path.write_text(json.dumps(dict(target_commitish=commit,body=notes,draft=True)),encoding='utf-8')
                release=json.loads(command('gh','api','--method','PATCH',f'repos/{repo}/releases/{release["id"]}',
                                           '--input',str(path)))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'notes.md';path.write_text(notes,encoding='utf-8')
            command('gh','release','create',tag,'--repo',repo,'--draft','--target',commit,
                    '--title','HLRD-SAFE '+tag+' — submission candidate','--notes-file',str(path))
        release=find_release(repo,tag)
        if not release:raise ValueError('CREATED_DRAFT_NOT_FOUND')
    assets={a['name']:a for a in release['assets']}
    for path in sorted(folder.iterdir()):
        if not path.is_file():continue
        digest='sha256:'+hashlib.sha256(path.read_bytes()).hexdigest()
        if path.name in assets:
            if assets[path.name].get('digest')!=digest or assets[path.name]['size']!=path.stat().st_size:
                raise ValueError('EXISTING_DRAFT_ASSET_DIFFERS:'+path.name)
        else:
            upload_asset(repo,release,path)
    release=json.loads(command('gh','api',f'repos/{repo}/releases/{release["id"]}'))
    assets={a['name']:a for a in release['assets']}
    for path in folder.iterdir():
        if path.is_file() and (assets[path.name].get('digest')!='sha256:'+hashlib.sha256(path.read_bytes()).hexdigest()
                or assets[path.name]['size']!=path.stat().st_size):
            raise ValueError('DRAFT_UPLOAD_NOT_VERIFIED:'+path.name)
    if not release['draft']:
        raise ValueError('DRAFT_WAS_UNEXPECTEDLY_PUBLISHED')
    print(json.dumps(dict(draft=True,source_commit=commit,assets=len(assets),url=release['html_url']),indent=2))


if __name__=='__main__':main()
