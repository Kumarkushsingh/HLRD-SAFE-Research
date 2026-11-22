"""Byte verification and safe materialization, without running archived Python."""
import hashlib
import gzip
import json
import os
import re
import zipfile
from pathlib import Path, PurePosixPath

def repository_root(value=None):
    if value:
        root = Path(value).resolve()
        if not (root / 'evidence/manifests/catalog.json').is_file():
            raise ValueError('REPOSITORY_CATALOG_NOT_FOUND')
        return root
    for base in (Path.cwd(), Path(__file__).resolve().parent):
        for candidate in (base, *base.parents):
            if (candidate / 'evidence/manifests/catalog.json').is_file():
                return candidate
    raise ValueError('REPOSITORY_REQUIRED: pass --repository /path/to/HLRD-SAFE-Research')

def safe_relative(raw):
    if not isinstance(raw,str) or not raw or '\\' in raw or ':' in raw:
        raise ValueError('UNSAFE_MANIFEST_PATH')
    path=PurePosixPath(raw)
    if path.is_absolute() or '..' in path.parts or '.' == raw:
        raise ValueError('UNSAFE_MANIFEST_PATH')
    return Path(*path.parts)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def catalog(root):
    doc=json.loads((root/'evidence/manifests/catalog.json').read_text())
    if 'group_shards' in doc:
        groups={}
        for item in doc['group_shards']:
            raw=(root/safe_relative(item['path'])).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=item['sha256']:raise ValueError('CATALOG_SHARD_HASH_MISMATCH')
            shard=json.loads(gzip.decompress(raw) if item['path'].endswith('.gz') else raw)
            key=shard.pop('group')
            if key not in groups:groups[key]=dict(shard,files=[])
            groups[key]['files'].extend(shard['files'])
        doc['groups']=groups
    safe_relative(doc['pack'])
    return doc

def verify_evidence(root):
    doc=catalog(root)
    pack=root/safe_relative(doc['pack'])
    if not pack.is_file():
        raise ValueError('EVIDENCE_ASSET_MISSING: place published-evidence.zip in artifacts/')
    if digest(pack)!=doc['pack_sha256']:
        raise ValueError('EVIDENCE_ASSET_HASH_MISMATCH')
    refs={}
    for group in doc['groups'].values():
        for row in group['files']:
            safe_relative(row['path'])
            key=row['sha256']
            if not re.fullmatch('[0-9a-f]{64}',key): raise ValueError('INVALID_OBJECT_DIGEST')
            if key in refs and refs[key]!=row['size_bytes']:raise ValueError('CONFLICTING_OBJECT_SIZE')
            refs[key]=row['size_bytes']
    with zipfile.ZipFile(pack) as z:
        if len(z.namelist())!=len(set(z.namelist())):raise ValueError('DUPLICATE_ASSET_ENTRIES')
        if set(z.namelist())!={'objects/'+key for key in refs}:raise ValueError('ASSET_INVENTORY_MISMATCH')
        for key,size in refs.items():
            raw=z.read('objects/'+key)
            if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=key:raise ValueError('OBJECT_HASH_MISMATCH:'+key)
    return dict(status='PASS',scope='archived_bytes_and_inventory',groups=len(doc['groups']),verified_objects=len(refs),provider_calls=0,solver_runs=0,qualifications='See docs/QUALIFICATIONS.md; this command does not rerun historical acceptance validators.')

def materialize(root,group,destination):
    doc=catalog(root)
    if group not in doc['groups']:raise ValueError('UNKNOWN_EVIDENCE_GROUP')
    target=Path(destination).absolute()
    # The explicitly selected parent may be a normal OS alias (macOS /var).
    # Anchor restoration at its canonical path; never follow a final output link.
    if target.is_symlink():raise ValueError('SYMLINK_OUTPUT_PATH')
    target=target.parent.resolve()/target.name
    if target.exists():raise ValueError('DESTINATION_EXISTS: choose a new directory')
    pack=root/safe_relative(doc['pack'])
    if digest(pack)!=doc['pack_sha256']:raise ValueError('EVIDENCE_ASSET_HASH_MISMATCH')
    rows=doc['groups'][group]['files']
    relatives=[safe_relative(r['path']) for r in rows]
    if len(set(relatives))!=len(relatives):raise ValueError('DUPLICATE_LOGICAL_PATH')
    # Validate every selected byte before creating the output directory.
    with zipfile.ZipFile(pack) as z:
        for row in rows:
            raw=z.read('objects/'+row['sha256'])
            if hashlib.sha256(raw).hexdigest()!=row['sha256'] or len(raw)!=row['size_bytes']:raise ValueError('OBJECT_HASH_MISMATCH')
        target.mkdir(parents=True,exist_ok=False)
        for row,relative in zip(rows,relatives):
            path=target/relative
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(z.read('objects/'+row['sha256']))
    return dict(status='PASS',group=group,files=len(rows),destination=str(target),executed=False)
