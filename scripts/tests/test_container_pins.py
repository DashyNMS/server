from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
DIGEST = re.compile(r'@sha256:[0-9a-f]{64}$')


class ContainerPinTests(unittest.TestCase):
    def test_dockerfile_base_images_are_digest_pinned(self):
        dockerfile = (ROOT / 'Dockerfile').read_text(encoding='utf-8')
        images = dict(re.findall(r'(?m)^ARG (\w+_IMAGE)=(\S+)$', dockerfile))
        self.assertTrue(images)
        for name, image in images.items():
            with self.subTest(arg=name):
                self.assertRegex(image, DIGEST)
        stages = set()
        for source, stage in re.findall(r'(?m)^FROM (\S+)(?: AS (\S+))?$', dockerfile):
            with self.subTest(source=source):
                variable = re.fullmatch(r'\$\{(\w+)\}', source)
                self.assertTrue(source in stages or (variable and variable[1] in images),
                                f'{source} must be a pinned *_IMAGE argument or an earlier stage')
            stages.add(stage)

    def test_compose_images_are_pinned(self):
        files = sorted((ROOT / 'compose').rglob('compose*.yml'))
        self.assertTrue(files)
        for path in files:
            for image in re.findall(r'(?m)^\s+image:\s*(\S+)$', path.read_text(encoding='utf-8')):
                with self.subTest(file=path.name, image=image):
                    if image.startswith('${DASHYNMS_IMAGE'):
                        # Operators choose the DashyNMS tag; the default must be a release, never latest.
                        self.assertRegex(image, r':\$\{DASHYNMS_VERSION:-\d+\.\d+\.\d+(?:\.\d+)?\}$')
                    else:
                        self.assertRegex(image, DIGEST)

    def test_dispatcher_wheels_have_hashes(self):
        requirements = (ROOT / 'docker/requirements-dispatcher.txt').read_text(encoding='utf-8')
        pins = re.findall(r'(?m)^([A-Za-z0-9_.-]+)==(\S+)$', requirements)
        hashes = (ROOT / 'docker/dispatcher-wheels.sha256').read_text(encoding='utf-8').splitlines()
        wheels = {}
        for line in hashes:
            digest, wheel = line.split('  ', 1)
            self.assertRegex(digest, r'^[0-9a-f]{64}$')
            wheels[wheel] = digest
        self.assertTrue(pins)
        self.assertEqual(len(pins), len(wheels))
        for name, version in pins:
            prefix = f"{re.sub(r'[-_.]+', '_', name)}-{version}-"
            with self.subTest(package=name):
                self.assertTrue(any(wheel.startswith(prefix) and wheel.endswith('.whl') for wheel in wheels),
                                f'{name}=={version} needs a wheel hash in docker/dispatcher-wheels.sha256')


if __name__ == '__main__':
    unittest.main()
