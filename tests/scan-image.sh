#!/usr/bin/env bash
# Scan a built image with a digest-pinned Trivy: write an SPDX SBOM, list every
# known vulnerability, then fail on HIGH or CRITICAL ones that have a fix.
# Usage: tests/scan-image.sh [image] [output directory]
#        (defaults dashynms-server:dev and artifacts/scan)
set -euo pipefail

TRIVY_IMAGE=aquasec/trivy:0.76.2@sha256:8f6bb947dbc528902e11f2f5be52f7b519f6a39d5d148f41166f2040499768fb

root="$(cd "$(dirname "$0")/.." && pwd)"
image="${1:-dashynms-server:dev}"
out="${2:-$root/artifacts/scan}"
mkdir -p "$out"
out="$(cd "$out" && pwd)"

# Trivy reads the image from the local Docker daemon. The named volume keeps its
# vulnerability database between local runs.
trivy=(docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v dashynms-trivy-cache:/root/.cache
  -v "$root:/src:ro" -v "$out:/out" -w /src "$TRIVY_IMAGE" image --quiet)

echo "Writing the SPDX SBOM to $out/sbom.spdx.json"
"${trivy[@]}" --format spdx-json --output /out/sbom.spdx.json "$image"

echo "Known vulnerabilities:"
"${trivy[@]}" --scanners vuln "$image"

echo "Checking for fixable HIGH and CRITICAL vulnerabilities"
"${trivy[@]}" --scanners vuln --skip-db-update --ignore-unfixed --severity HIGH,CRITICAL --exit-code 1 "$image"
echo "Image scan passed"
