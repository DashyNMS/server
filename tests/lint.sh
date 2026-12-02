#!/usr/bin/env bash
# Lint the Dockerfile with Hadolint and every tracked shell script with ShellCheck,
# using digest-pinned tool images. Usage: tests/lint.sh
set -euo pipefail

HADOLINT_IMAGE=hadolint/hadolint:v2.15.1@sha256:32dac94127fd60b7b7e3fbfc65e1383b9b5e25c9bfd7b8536de7a539fe68a12d
SHELLCHECK_IMAGE=koalaman/shellcheck:v0.11.0@sha256:61862eba1fcf09a484ebcc6feea46f1782532571a34ed51fedf90dd25f925a8d

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

# A shell script has a shell shebang or, when it is only sourced, a shell directive.
scripts=()
while IFS= read -r file; do
  if head -n 2 "$file" | grep -Eq '^(#!.*\b(ba)?sh\b|# shellcheck shell=)'; then
    scripts+=("$file")
  fi
done < <(git ls-files)

echo "Hadolint: Dockerfile"
docker run --rm -v "$root:/src:ro" -w /src "$HADOLINT_IMAGE" hadolint Dockerfile

echo "ShellCheck: ${scripts[*]}"
docker run --rm -v "$root:/src:ro" -w /src "$SHELLCHECK_IMAGE" --external-sources "${scripts[@]}"

echo "Lint passed"
