import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

path = Path(__file__).resolve().parents[1] / 'librenms_source.py'
spec = importlib.util.spec_from_file_location('librenms_source', path)
source = importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)

VALID = {
    'schema': 1,
    'repository': 'librenms/librenms',
    'url': 'https://github.com/librenms/librenms.git',
    'tag': '26.11.0',
    'commit': 'a' * 40,
    'published_at': '2026-11-16T12:58:31Z',
    'licence': {'spdx': 'GPL-3.0-or-later', 'file': 'LICENSE.txt', 'notices': 'NOTICES.md'},
}


class LibreNMSSourceTests(unittest.TestCase):
    def test_repository_lock_file_is_valid(self):
        data = source.load()
        self.assertEqual(data['repository'], 'librenms/librenms')

    def test_dockerfile_reads_the_lock_file(self):
        dockerfile = (source.ROOT / 'Dockerfile').read_text(encoding='utf-8')
        self.assertIn('sources/librenms.json', dockerfile)
        self.assertNotRegex(dockerfile, r'(?m)^ARG LIBRENMS_(?:TAG|COMMIT|VERSION)=')

    def test_valid_example_passes(self):
        self.assertEqual(source.validate(VALID), [])

    def test_hotfix_tags_are_accepted(self):
        data = dict(VALID, tag='26.9.1.1')
        self.assertEqual(source.validate(data), [])

    def test_rejects_mutable_or_abbreviated_commits(self):
        for commit in ('master', '49d74d0', 'A' * 40, '0' * 39, '0' * 64):
            with self.subTest(commit=commit):
                self.assertTrue(source.validate(dict(VALID, commit=commit)))

    def test_rejects_pre_release_and_branch_tags(self):
        for tag in ('master', 'v26.11.0', '26.11.0-rc1', '26.13.0', '26.11'):
            with self.subTest(tag=tag):
                self.assertTrue(source.validate(dict(VALID, tag=tag)))

    def test_rejects_other_repositories(self):
        self.assertTrue(source.validate(dict(VALID, repository='example/librenms')))
        self.assertTrue(source.validate(dict(VALID, url='https://example.net/librenms.git')))

    def test_requires_upstream_licence_metadata(self):
        data = copy.deepcopy(VALID)
        data['licence']['spdx'] = 'MIT'
        self.assertTrue(source.validate(data))
        data = copy.deepcopy(VALID)
        del data['licence']
        self.assertTrue(source.validate(data))

    def test_rejects_unknown_keys_and_bad_dates(self):
        self.assertTrue(source.validate(dict(VALID, branch='master')))
        self.assertTrue(source.validate(dict(VALID, published_at='2026-02-30T00:00:00Z')))
        self.assertTrue(source.validate(dict(VALID, published_at='16 November 2026')))

    def test_requires_notices_file(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertTrue(source.validate(VALID, Path(folder)))

    def test_load_reports_invalid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            lock = Path(folder) / 'librenms.json'
            lock.write_text('{', encoding='utf-8')
            with self.assertRaises(ValueError):
                source.load(lock)
            lock.write_text(json.dumps(dict(VALID, schema=2)), encoding='utf-8')
            with self.assertRaises(ValueError):
                source.load(lock)

    def test_cli_prints_requested_field(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(source.main(['--field', 'tag']), 0)
        self.assertEqual(output.getvalue().strip(), source.load()['tag'])


if __name__ == '__main__':
    unittest.main()
