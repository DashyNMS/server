"""Recognise the pinned LibreNMS commit, a public hash, so pin updates need no baseline change.

The shared security check calls is_catalogue_digest when this file exists.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources/librenms.json"


def is_catalogue_digest(secret, filename):
    if (ROOT / filename).resolve() != SOURCE or not SOURCE.is_file():
        return False
    return secret == json.loads(SOURCE.read_text(encoding="utf-8")).get("commit")
