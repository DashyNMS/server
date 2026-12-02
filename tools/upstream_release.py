"""Plan release work from the pinned LibreNMS release; never execute upstream code.

    plan          is the pinned release unpublished here, and is there a newer stable one to pin?
    pin VERSION   write that newer stable release to sources/librenms.json
    fix VERSION   check a DashyNMS-only release such as 26.11.0-server.1 can be published

Results go to stdout and $GITHUB_OUTPUT as key=value lines.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import librenms_source  # noqa: E402

UPSTREAM = "repos/librenms/librenms/"
SHA = re.compile(r"[0-9a-f]{40}")


class NotFound(Exception):
    pass


def api(endpoint):
    result = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True)
    if result.returncode:
        if "HTTP 404" in result.stderr:
            raise NotFound(endpoint)
        raise RuntimeError("GitHub lookup failed: " + endpoint)
    return json.loads(result.stdout)


def exists(fetch, endpoint):
    try:
        fetch(endpoint)
    except NotFound:
        return False
    return True


def version_key(tag):
    return tuple(int(part) for part in tag.split("."))


def stable_release(fetch=api, tag=None):
    """The newest, or the named, official stable release with the commit its tag points to."""
    release = fetch(UPSTREAM + (f"releases/tags/{tag}" if tag else "releases/latest"))
    found = release.get("tag_name", "")
    if (release.get("draft") or release.get("prerelease") or not librenms_source.TAG.fullmatch(found)
            or (tag and found != tag)):
        raise ValueError(f"LibreNMS {tag or 'latest'} is not an official stable release")
    tag = found
    ref = fetch(UPSTREAM + "git/ref/tags/" + tag)["object"]
    # Annotated tags point at a tag object; follow them to the commit.
    for _ in range(8):
        if not SHA.fullmatch(ref.get("sha", "")):
            break
        if ref.get("type") == "commit":
            return {"tag": tag, "commit": ref["sha"], "published_at": release.get("published_at", "")}
        if ref.get("type") != "tag":
            break
        ref = fetch(UPSTREAM + "git/tags/" + ref["sha"])["object"]
    raise ValueError(f"LibreNMS tag {tag} does not resolve to a commit")


def release_plan(repository, lock, fetch=api):
    """Publish the pinned release if this repository has no release for it, and bump to a newer one."""
    target = f"repos/{repository}/"
    pinned = lock["tag"]
    publish = not exists(fetch, target + "releases/tags/v" + pinned)
    if publish and exists(fetch, target + "git/ref/tags/v" + pinned):
        raise ValueError(f"Tag v{pinned} exists without a release; review the incomplete publication before retrying")
    plan = {"tag": pinned, "publish": publish, "bump": False, "version": ""}
    newest = stable_release(fetch)
    # One pull request per release: an open one is waiting for CI, and a closed one was declined.
    # A branch left by a failed attempt has none, so the next run replaces it.
    owner = repository.split("/")[0]
    if (version_key(newest["tag"]) > version_key(pinned)
            and not fetch(f"{target}pulls?state=all&head={owner}:release/librenms-{newest['tag']}")):
        plan.update(bump=True, version=newest["tag"])
    return plan


def pinned_lock(release, lock):
    if version_key(release["tag"]) <= version_key(lock["tag"]):
        raise ValueError(f"LibreNMS {release['tag']} is not newer than the pinned {lock['tag']}")
    updated = {**lock, **release}
    errors = librenms_source.validate(updated)
    if errors:
        raise ValueError("; ".join(errors))
    return updated


def fix_plan(repository, lock, version, fetch=api):
    """A DashyNMS-only release of the pinned LibreNMS release, after that release is published."""
    pinned = lock["tag"]
    if not re.fullmatch(re.escape(pinned) + r"-server\.[1-9][0-9]*", version):
        raise ValueError(f"Use {pinned}-server.N, where {pinned} is the pinned LibreNMS release")
    target = f"repos/{repository}/"
    if not exists(fetch, target + "releases/tags/v" + pinned):
        raise ValueError(f"Publish LibreNMS {pinned} before a DashyNMS-only release of it")
    if exists(fetch, target + "git/ref/tags/v" + version):
        raise ValueError(f"v{version} is already published")
    return {"version": version}


def write_outputs(output):
    lines = "".join(f"{key}={str(value).lower() if isinstance(value, bool) else value}\n"
                    for key, value in output.items())
    sys.stdout.write(lines)
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            stream.write(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan")
    commands.add_parser("pin").add_argument("version")
    commands.add_parser("fix").add_argument("version")
    args = parser.parse_args(argv)
    lock = librenms_source.load()
    try:
        if args.command == "plan":
            write_outputs(release_plan(os.environ["GITHUB_REPOSITORY"], lock))
        elif args.command == "pin":
            if not librenms_source.TAG.fullmatch(args.version):
                raise ValueError("Use a stable LibreNMS version such as 26.12.0")
            updated = pinned_lock(stable_release(tag=args.version), lock)
            librenms_source.SOURCE.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8", newline="\n")
            write_outputs({"version": updated["tag"]})
        else:
            write_outputs(fix_plan(os.environ["GITHUB_REPOSITORY"], lock, args.version))
    except ValueError as error:
        sys.exit(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
