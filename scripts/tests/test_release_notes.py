import importlib.util
from pathlib import Path
import tempfile
import unittest

path = Path(__file__).resolve().parents[2] / 'tools/release_notes.py'
spec = importlib.util.spec_from_file_location('release_notes', path)
notes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(notes)

LOCK = {'tag': '26.11.0', 'commit': 'a' * 40}


class ReleaseNotesTests(unittest.TestCase):
    def test_repository_notes_are_valid(self):
        notes.sections(notes.NEXT.read_text(encoding='utf-8'))

    def test_keeps_changes_in_heading_order_and_drops_empty_headings(self):
        text = '## Fixed\n\n- **B:** fixed (#2).\n  continued\n\n## New\n\n- **A:** new (#1).\n\n## Changed\n'
        self.assertEqual(notes.render(notes.sections(text)),
                         '## New\n\n- **A:** new (#1).\n\n## Fixed\n\n- **B:** fixed (#2).\n  continued\n')

    def test_rejects_malformed_notes(self):
        for text in ('## Removed\n\n- x\n', '- loose change\n', '## New\n\nprose\n', '# Title\n',
                     '## New\n\n- a\n\n## New\n\n- b\n', 'intro\n\n## New\n\n- a\n'):
            with self.assertRaises(ValueError, msg=text):
                notes.sections(text)

    def test_release_notes_put_changes_above_the_summary(self):
        body = notes.release_notes('26.11.0', '## New\n\n- **A:** new (#1).\n', LOCK)
        self.assertTrue(body.startswith('## New\n\n- **A:** new (#1).\n\n---\n\nDashyNMS Server 26.11.0, built from LibreNMS 26.11.0'))
        self.assertIn('`ghcr.io/dashynms/server:26.11.0`', body)
        self.assertIn('`docker.io/dashynms/server:26.11.0`', body)

    def test_writes_notes_into_a_new_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'artifacts/notes.md'
            self.assertEqual(notes.main(['--version', '26.11.0', '--output', str(output)]), 0)
            self.assertIn('DashyNMS Server 26.11.0', output.read_text(encoding='utf-8'))

    def test_release_without_changes_has_only_the_summary(self):
        body = notes.release_notes('26.11.0-server.1', '## New\n\n## Fixed\n', LOCK)
        self.assertTrue(body.startswith('DashyNMS Server 26.11.0-server.1, built from LibreNMS 26.11.0'))


if __name__ == '__main__':
    unittest.main()
