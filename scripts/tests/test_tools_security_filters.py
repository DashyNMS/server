import importlib.util
import json
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[2] / 'tools/security_filters.py'
spec = importlib.util.spec_from_file_location('tools_security_filters', path)
filters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(filters)


class PinnedCommitFilterTests(unittest.TestCase):
    def test_allows_only_the_pinned_commit_in_the_lock_file(self):
        commit = json.loads(filters.SOURCE.read_text(encoding='utf-8'))['commit']
        self.assertTrue(filters.is_catalogue_digest(commit, 'sources/librenms.json'))
        self.assertFalse(filters.is_catalogue_digest('0' * 40, 'sources/librenms.json'))
        self.assertFalse(filters.is_catalogue_digest(commit, 'README.md'))


if __name__ == '__main__':
    unittest.main()
