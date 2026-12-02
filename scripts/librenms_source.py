"""Validate the pinned upstream LibreNMS release in sources/librenms.json."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources/librenms.json"

REPOSITORY = "librenms/librenms"
URL = "https://github.com/librenms/librenms.git"
LICENCE = {"spdx": "GPL-3.0-or-later", "file": "LICENSE.txt", "notices": "NOTICES.md"}
KEYS = {"schema", "repository", "url", "tag", "commit", "published_at", "licence"}
# Stable LibreNMS releases use YY.M.PATCH, with an occasional fourth hotfix part (26.9.1.1).
TAG = re.compile(r"[0-9]{2}\.(?:[1-9]|1[0-2])\.(?:0|[1-9][0-9]*)(?:\.[1-9][0-9]*)?")
COMMIT = re.compile(r"[0-9a-f]{40}")
TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


def validate(data, root=ROOT):
    """Return a list of problems with a parsed lock file; an empty list means it is valid."""
    if not isinstance(data, dict):
        return ["expected a JSON object"]
    errors = []
    if set(data) != KEYS:
        missing = sorted(KEYS - set(data))
        extra = sorted(set(data) - KEYS)
        if missing:
            errors.append(f"missing keys: {', '.join(missing)}")
        if extra:
            errors.append(f"unexpected keys: {', '.join(extra)}")
    if data.get("schema") != 1:
        errors.append("schema must be 1")
    if data.get("repository") != REPOSITORY:
        errors.append(f"repository must be {REPOSITORY}")
    if data.get("url") != URL:
        errors.append(f"url must be {URL}")
    tag = data.get("tag")
    if not isinstance(tag, str) or not TAG.fullmatch(tag):
        errors.append("tag must be a stable LibreNMS release such as 26.11.0")
    commit = data.get("commit")
    if not isinstance(commit, str) or not COMMIT.fullmatch(commit):
        errors.append("commit must be a full 40-character lower-case SHA")
    published = data.get("published_at")
    if not isinstance(published, str) or not TIMESTAMP.fullmatch(published):
        errors.append("published_at must be a UTC timestamp such as 2026-11-16T12:58:31Z")
    else:
        try:
            datetime.strptime(published, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            errors.append("published_at is not a real date and time")
    if data.get("licence") != LICENCE:
        errors.append(f"licence must be {json.dumps(LICENCE)}")
    elif not (root / LICENCE["notices"]).is_file():
        errors.append(f"{LICENCE['notices']} must exist alongside the lock file")
    return errors


def load(path=SOURCE, root=ROOT):
    """Parse and validate a lock file, raising ValueError with every problem found."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"{path}: {error}") from error
    errors = validate(data, root)
    if errors:
        raise ValueError(f"{path}: " + "; ".join(errors))
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default=str(SOURCE))
    parser.add_argument("--field", choices=["tag", "commit"], help="print one field for build scripts")
    args = parser.parse_args(argv)
    try:
        data = load(args.path)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(data[args.field] if args.field else f"LibreNMS {data['tag']} at {data['commit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
