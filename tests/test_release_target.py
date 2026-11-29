import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
import subprocess
import tempfile

spec = importlib.util.spec_from_file_location('release_target', Path(__file__).resolve().parents[1] / 'scripts/check_release_target.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ReleaseTargetTests(unittest.TestCase):
    def test_later_commit_does_not_reuse_published_release(self):
        self.assertFalse(m.eligible('b' * 40, 'a' * 40))
        self.assertTrue(m.eligible('a' * 40, 'a' * 40))
        self.assertTrue(m.eligible('a' * 40, None))

    def test_lightweight_and_annotated_tags(self):
        self.assertEqual(m.parse_target('a' * 40 + ' refs/tags/v0.1.0\n'), 'a' * 40)
        text = 'a' * 40 + ' refs/tags/v0.1.0\n' + 'b' * 40 + ' refs/tags/v0.1.0^{}\n'
        self.assertEqual(m.parse_target(text), 'b' * 40)
        self.assertIsNone(m.parse_target(''))

    def test_invalid_or_duplicate_remote_records_fail_closed(self):
        for text in ('broken', 'a' * 40 + ' refs/tags/other',
                     ('a' * 40 + ' refs/tags/v0.1.0\n') * 2):
            with self.assertRaises(ValueError):
                m.parse_target(text)

    def test_invalid_head_is_rejected(self):
        with self.assertRaises(ValueError):
            m.eligible('not-a-sha', None)

    def test_remote_lookup_failure_never_produces_release_permission(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'job-output'
            class Head:
                stdout = 'a' * 40 + '\n'
            failure = subprocess.CalledProcessError(128, ['git', 'ls-remote'])
            with patch.dict('os.environ', {'GITHUB_OUTPUT': str(output)}):
                with patch.object(m.subprocess, 'run', side_effect=[Head(), failure]):
                    with self.assertRaises(subprocess.CalledProcessError):
                        m.check()
            self.assertFalse(output.exists())
