"""Check docs/releases/next.md, or write a release's notes from it.

    release_notes.py                                check the notes
    release_notes.py --version V --output notes.md  write the GitHub Release notes for image version V
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import librenms_source  # noqa: E402

HEADINGS = ("Breaking", "New", "Changed", "Fixed")
NEXT = ROOT / "docs/releases/next.md"


def sections(text):
    """Each heading's changes, with their continuation lines. Empty headings are allowed and left out."""
    found = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            if current not in HEADINGS:
                raise ValueError(f"next.md has the heading {current!r}. Use {', '.join(HEADINGS)}.")
            if current in found:
                raise ValueError(f"next.md has the heading {current} twice.")
            found[current] = []
        elif line.startswith("#"):
            raise ValueError(f"next.md has the heading {line!r}. Use ## {', ## '.join(HEADINGS)}.")
        elif current is not None and line.startswith("- "):
            found[current].append(line)
        elif current is not None and line.strip():
            if not found[current]:
                raise ValueError(f"next.md has text under {current} that isn't a change.")
            found[current][-1] += "\n" + line
        elif line.strip():
            raise ValueError("next.md has text that isn't under a heading.")
    return {heading: changes for heading, changes in found.items() if changes}


def render(found):
    return "\n".join(f"## {heading}\n\n" + "\n".join(found[heading]) + "\n" for heading in HEADINGS if heading in found)


def release_notes(version, text, lock):
    summary = (f"DashyNMS Server {version}, built from LibreNMS {lock['tag']} "
               f"([`{lock['commit'][:12]}`](https://github.com/librenms/librenms/commit/{lock['commit']})).\n\n"
               f"- `ghcr.io/dashynms/server:{version}`\n"
               f"- `docker.io/dashynms/server:{version}`\n\n"
               "Each image covers `linux/amd64` and `linux/arm64` and carries signed build provenance and an SPDX SBOM. "
               "Check them with `gh attestation verify oci://ghcr.io/dashynms/server:" + version + " --owner DashyNMS`.\n")
    notes = render(sections(text))
    return f"{notes}\n---\n\n{summary}" if notes else summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if bool(args.version) != bool(args.output):
        parser.error("--version and --output go together")
    try:
        text = NEXT.read_text(encoding="utf-8")
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(release_notes(args.version, text, librenms_source.load()), encoding="utf-8", newline="\n")
        else:
            sections(text)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
