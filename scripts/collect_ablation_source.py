"""Collect only the original launcher source, never its outputs or credentials."""
import argparse
import hashlib
import json
import stat
import zipfile
from pathlib import Path

TOP = ('ABLATION.sh', 'QUALIFY.py', 'README.md', 'design.json',
       'expected_engine_source.json', 'protocol.md', 'qualification.json', 'run_ablation.py')


def collect(source, output):
    root = Path(source).resolve(strict=True)
    target = Path(output).absolute()
    if not root.is_dir() or target.exists() or target.is_symlink():
        raise ValueError('Source must be a directory and output must not exist')
    paths = [root / name for name in TOP if (root / name).exists()]
    for directory in ('paired_ablation', 'tests'):
        folder = root / directory
        if folder.is_symlink():
            raise ValueError('Symlink source directory refused: ' + directory)
        if folder.is_dir():
            paths.extend(folder.rglob('*.py'))
    names = {str(p.relative_to(root).as_posix()) for p in paths}
    required = {'ABLATION.sh', 'run_ablation.py', 'expected_engine_source.json', 'paired_ablation/core.py', 'paired_ablation/engine.py'}
    if not required <= names:
        raise ValueError('Wrong or incomplete launcher folder; missing: ' + ', '.join(sorted(required - names)))
    files = {}
    for path in sorted(paths):
        relative = path.relative_to(root)
        if any((root / Path(*relative.parts[:i])).is_symlink() for i in range(1, len(relative.parts) + 1)):
            raise ValueError('Symlink source refused: ' + str(relative))
        before = path.stat()
        if not stat.S_ISREG(before.st_mode) or before.st_size > 16 * 1024**2:
            raise ValueError('Unexpected source file: ' + str(relative))
        raw = path.read_bytes()
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError('Source changed during collection: ' + str(relative))
        files[relative.as_posix()] = raw
    manifest = dict(format='hlrd_safe_ablation_source_collection_v1', scope='launcher_only',
                    historical_engine_bytes_included=False, execution_performed=False,
                    files=[dict(path=n, size_bytes=len(b), sha256=hashlib.sha256(b).hexdigest()) for n, b in files.items()])
    # Exclusive creation protects any existing export. No historical file is changed.
    with target.open('xb') as stream, zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, raw in files.items():
            archive.writestr('launcher/' + name, raw)
        archive.writestr('collection_manifest.json', json.dumps(manifest, indent=2) + '\n')
    return dict(status='PASS', archive=str(target), files=len(files),
                sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                source_modified=False, historical_engine_bytes_included=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(collect(args.source, args.output), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, str(exc) + '\n')


if __name__ == '__main__':
    main()
