import importlib.util
import json
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[2] / 'tools/upstream_release.py'
spec = importlib.util.spec_from_file_location('upstream_release', path)
upstream = importlib.util.module_from_spec(spec)
spec.loader.exec_module(upstream)

REPO = 'DashyNMS/server'
LOCK = json.loads((Path(__file__).resolve().parents[2] / 'sources/librenms.json').read_text(encoding='utf-8'))
LOCK = {**LOCK, 'tag': '26.11.0'}
COMMIT = 'b' * 40
TAG_OBJECT = 'c' * 40


def github(responses):
    """A fake gh api lookup: unknown endpoints are missing."""
    def fetch(endpoint):
        if endpoint not in responses:
            raise upstream.NotFound(endpoint)
        return responses[endpoint]
    return fetch


def upstream_release(tag='26.12.0', annotated=False, **release):
    responses = {
        f'repos/{REPO}/pulls?state=all&head=DashyNMS:release/librenms-{tag}': [],
        'repos/librenms/librenms/releases/latest': {'tag_name': tag, 'published_at': '2026-12-01T10:00:00Z', **release},
        f'repos/librenms/librenms/releases/tags/{tag}': {'tag_name': tag, 'published_at': '2026-12-01T10:00:00Z', **release},
    }
    if annotated:
        responses[f'repos/librenms/librenms/git/ref/tags/{tag}'] = {'object': {'type': 'tag', 'sha': TAG_OBJECT}}
        responses[f'repos/librenms/librenms/git/tags/{TAG_OBJECT}'] = {'object': {'type': 'commit', 'sha': COMMIT}}
    else:
        responses[f'repos/librenms/librenms/git/ref/tags/{tag}'] = {'object': {'type': 'commit', 'sha': COMMIT}}
    return responses


class StableReleaseTests(unittest.TestCase):
    def test_resolves_lightweight_and_annotated_tags(self):
        for annotated in (False, True):
            release = upstream.stable_release(github(upstream_release(annotated=annotated)))
            self.assertEqual(release, {'tag': '26.12.0', 'commit': COMMIT, 'published_at': '2026-12-01T10:00:00Z'})

    def test_accepts_hotfix_tags(self):
        self.assertEqual(upstream.stable_release(github(upstream_release('26.9.1.1')))['tag'], '26.9.1.1')

    def test_rejects_drafts_prereleases_and_unusual_tags(self):
        for responses in (upstream_release(draft=True), upstream_release(prerelease=True),
                          upstream_release('v26.12.0'), upstream_release('26.12.0-rc1')):
            with self.assertRaises(ValueError):
                upstream.stable_release(github(responses))

    def test_named_release_must_match(self):
        responses = upstream_release()
        responses['repos/librenms/librenms/releases/tags/26.12.1'] = {'tag_name': '26.12.0'}
        with self.assertRaises(ValueError):
            upstream.stable_release(github(responses), '26.12.1')

    def test_rejects_tags_that_do_not_reach_a_commit(self):
        responses = upstream_release()
        responses['repos/librenms/librenms/git/ref/tags/26.12.0'] = {'object': {'type': 'tree', 'sha': COMMIT}}
        with self.assertRaises(ValueError):
            upstream.stable_release(github(responses))
        responses['repos/librenms/librenms/git/ref/tags/26.12.0'] = {'object': {'type': 'tag', 'sha': TAG_OBJECT}}
        responses[f'repos/librenms/librenms/git/tags/{TAG_OBJECT}'] = {'object': {'type': 'tag', 'sha': TAG_OBJECT}}
        with self.assertRaises(ValueError):
            upstream.stable_release(github(responses))


class ReleasePlanTests(unittest.TestCase):
    def test_unpublished_pin_is_published(self):
        plan = upstream.release_plan(REPO, LOCK, github(upstream_release('26.11.0')))
        self.assertEqual(plan, {'tag': '26.11.0', 'publish': True, 'bump': False, 'version': ''})

    def test_published_pin_with_newer_release_is_bumped(self):
        responses = upstream_release()
        responses[f'repos/{REPO}/releases/tags/v26.11.0'] = {}
        plan = upstream.release_plan(REPO, LOCK, github(responses))
        self.assertEqual(plan, {'tag': '26.11.0', 'publish': False, 'bump': True, 'version': '26.12.0'})

    def test_open_or_declined_pin_update_is_not_repeated(self):
        responses = upstream_release()
        responses[f'repos/{REPO}/releases/tags/v26.11.0'] = {}
        responses[f'repos/{REPO}/pulls?state=all&head=DashyNMS:release/librenms-26.12.0'] = [{'number': 20}]
        self.assertFalse(upstream.release_plan(REPO, LOCK, github(responses))['bump'])

    def test_older_release_is_ignored(self):
        responses = upstream_release('26.10.2')
        responses[f'repos/{REPO}/releases/tags/v26.11.0'] = {}
        self.assertFalse(upstream.release_plan(REPO, LOCK, github(responses))['bump'])

    def test_tag_without_release_stops_for_review(self):
        responses = upstream_release('26.11.0')
        responses[f'repos/{REPO}/git/ref/tags/v26.11.0'] = {}
        with self.assertRaises(ValueError):
            upstream.release_plan(REPO, LOCK, github(responses))


class PinTests(unittest.TestCase):
    def test_pins_newer_release(self):
        release = {'tag': '26.12.0', 'commit': COMMIT, 'published_at': '2026-12-01T10:00:00Z'}
        self.assertEqual(upstream.pinned_lock(release, LOCK), {**LOCK, **release})

    def test_never_moves_backwards(self):
        release = {'tag': '26.10.2', 'commit': COMMIT, 'published_at': '2026-10-01T10:00:00Z'}
        with self.assertRaises(ValueError):
            upstream.pinned_lock(release, LOCK)

    def test_rejects_invalid_lock(self):
        release = {'tag': '26.12.0', 'commit': COMMIT, 'published_at': '2026-12-01'}
        with self.assertRaises(ValueError):
            upstream.pinned_lock(release, LOCK)


class FixPlanTests(unittest.TestCase):
    released = {f'repos/{REPO}/releases/tags/v26.11.0': {}}

    def test_accepts_next_fix_release(self):
        self.assertEqual(upstream.fix_plan(REPO, LOCK, '26.11.0-server.1', github(self.released)),
                         {'version': '26.11.0-server.1'})

    def test_rejects_other_versions(self):
        for version in ('26.11.0', '26.11.0-server.0', '26.10.0-server.1', '26.11.0-server.1 ', '26x11x0-server.1'):
            with self.assertRaises(ValueError, msg=version):
                upstream.fix_plan(REPO, LOCK, version, github(self.released))

    def test_needs_the_upstream_release_first(self):
        with self.assertRaises(ValueError):
            upstream.fix_plan(REPO, LOCK, '26.11.0-server.1', github({}))

    def test_never_republishes(self):
        responses = {**self.released, f'repos/{REPO}/git/ref/tags/v26.11.0-server.1': {}}
        with self.assertRaises(ValueError):
            upstream.fix_plan(REPO, LOCK, '26.11.0-server.1', github(responses))


if __name__ == '__main__':
    unittest.main()
