"""Keep later main-branch CI from rebuilding an existing immutable release."""
import json
import os
from pathlib import Path
import re
import subprocess

TAG = 'v0.1.0'


def parse_target(text):
    refs = {}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 2 or not re.fullmatch('[0-9a-f]{40}', fields[0]):
            raise ValueError('INVALID_REMOTE_TAG_RECORD')
        sha, ref = fields
        if ref not in ('refs/tags/' + TAG, 'refs/tags/' + TAG + '^{}') or ref in refs:
            raise ValueError('UNEXPECTED_REMOTE_TAG_RECORD')
        refs[ref] = sha
    return refs.get('refs/tags/' + TAG + '^{}', refs.get('refs/tags/' + TAG))


def eligible(head, target):
    if not re.fullmatch('[0-9a-f]{40}', head):
        raise ValueError('INVALID_HEAD')
    return target is None or target == head


def check():
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], check=True,
                          capture_output=True, text=True).stdout.strip()
    # A failed remote lookup is an error, never permission to create a tag.
    remote = subprocess.run(['git', 'ls-remote', '--tags', 'origin',
                             'refs/tags/' + TAG, 'refs/tags/' + TAG + '^{}'],
                            check=True, capture_output=True, text=True).stdout
    target = parse_target(remote)
    allow = eligible(head, target)
    report = {'head': head, 'release_tag': TAG, 'existing_tag_target': target,
              'release_eligible': allow,
              'scope': 'Build routing only; existing approval and publication checks still apply.'}
    if os.environ.get('GITHUB_OUTPUT'):
        with Path(os.environ['GITHUB_OUTPUT']).open('a') as stream:
            stream.write('release_eligible=' + str(allow).lower() + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    check()
