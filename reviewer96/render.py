"""Compile the unchanged dossier in an isolated TeX container; open via the OS."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys


def docker_tex_command(args, directory, image_id):
    cmd = ['docker', 'run', '--rm', '--network', 'none', '--read-only',
           '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
           '--memory', '1g', '--cpus', '2', '--pids-limit', '128',
           '--tmpfs', '/tmp:rw,nosuid,nodev,size=128m,mode=1777',
           '--user', str(getattr(os, 'getuid', lambda: 10001)()) + ':' + str(getattr(os, 'getgid', lambda: 10001)()),
           '--env', 'HOME=/tmp', '--env', 'openin_any=p', '--env', 'openout_any=p',
           '--mount', 'type=bind,source=' + str(Path(directory).resolve()) + ',target=/work',
           '--workdir', '/work', image_id]
    return cmd + list(args[1:])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--engine', type=Path, required=True)
    p.add_argument('--run-dir', type=Path, required=True)
    p.add_argument('--output-root', type=Path, required=True)
    p.add_argument('--open', action='store_true')
    a = p.parse_args()
    sys.path.insert(0, str(a.engine / 'src'))
    spec = importlib.util.spec_from_file_location('reviewer_dossier', Path(__file__).with_name('dossier54295.py'))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    actual_run = subprocess.run
    image_id = actual_run(['docker', 'image', 'inspect', '--format', '{{.Id}}',
                          'hlrd-safe-review-pdf:5.42.96'], check=True, capture_output=True, text=True).stdout.strip()
    if not image_id.startswith('sha256:'): raise ValueError('PDF image identity unavailable')
    module.compiler_path = lambda: '__reviewer96_container_pdflatex__'
    def run(command, **kw):
        if command[0] != '__reviewer96_container_pdflatex__': return actual_run(command, **kw)
        command = docker_tex_command(command, kw.pop('cwd'), image_id)
        # Do not propagate API keys or a licence into the TeX container.
        kw.pop('env', None)
        return actual_run(command, **kw)
    module.subprocess.run = run
    try:
        result = module.render(a.engine, a.run_dir, a.output_root, a.open)
    finally:
        module.subprocess.run = actual_run
    result['renderer_image_id'] = image_id
    print(json.dumps(result, indent=2))
    return 0 if (result.get('complete_dossier') or {}).get('status') == 'COMPILED' else 2

if __name__ == '__main__': raise SystemExit(main())
