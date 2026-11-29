"""Release integrity checks: altered bundle bytes and mismatched tags fail closed."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/f'{name}.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
builder=load('build_submission_release')
freeze=load('verify_phase1_freeze')

class ReleaseIntegrityTests(unittest.TestCase):
    def test_bundle_corruption_and_unexpected_files_rejected(self):
        raw=b'full precision, preserved\r\n'
        manifest={'archive_prefix':'package/','source_files':[{'path':'results.csv','size_bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}]}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'source.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('package/results.csv',raw)
            builder.verify_bundle(p,manifest)
            with zipfile.ZipFile(p,'w') as z:z.writestr('package/results.csv',raw.replace(b'\r\n',b'\n'))
            with self.assertRaisesRegex(ValueError,'BUNDLE_SOURCE_BYTES_DIFFER'):builder.verify_bundle(p,manifest)
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('package/results.csv',raw);z.writestr('package/unexpected','extra')
            with self.assertRaisesRegex(ValueError,'BUNDLE_INVENTORY'):builder.verify_bundle(p,manifest)

    def test_final_tag_must_exist_and_match_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Path(tmp)
            def git(*args):return subprocess.run(['git','-C',str(r),*args],check=True,capture_output=True,text=True).stdout.strip()
            git('init');git('config','user.name','Release Test');git('config','user.email','test@example.invalid')
            (r/'a').write_text('original');git('add','a');git('commit','-m','original')
            m={'final_target_commit':'refs/tags/v0.1.0','final_tag':'v0.1.0'}
            with self.assertRaisesRegex(ValueError,'FINAL_TAG_NOT_AVAILABLE'):freeze.verify_final_target(r,m)
            git('tag','v0.1.0');self.assertEqual(freeze.verify_final_target(r,m),git('rev-parse','HEAD'))
            (r/'a').write_text('later');git('commit','-am','later')
            with self.assertRaisesRegex(ValueError,'FINAL_TAG_DOES_NOT_MATCH'):freeze.verify_final_target(r,m)
