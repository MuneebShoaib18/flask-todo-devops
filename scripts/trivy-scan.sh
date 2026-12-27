#!/usr/bin/env bash
# Module 8: scan our images for known vulnerabilities.
# HIGH and CRITICAL findings are reported. A CRITICAL one with a fix available
# fails the build.
source "$(dirname "$0")/common.sh"

# Pinned on purpose. In March 2026 attackers published malicious Trivy images
# (0.69.4 to 0.69.6, and "latest"), so never use "latest" here.
trivy_image=aquasec/trivy:0.76.2
mkdir -p reports/images
status=0

for name in backend frontend; do
  # Scan a saved copy, so the scanner never gets control of the Docker socket.
  docker save --output "reports/images/$name.tar" "$(image_of "$name")"
  trivy=(docker run --rm --volume "$PWD/reports/images:/scan:ro"
    --volume trivy-cache:/root/.cache/trivy "$trivy_image"
    image --input "/scan/$name.tar" --scanners vuln --ignore-unfixed)

  echo "=== $name: HIGH and CRITICAL"
  "${trivy[@]}" --quiet --severity HIGH,CRITICAL | tee "reports/trivy-$name.txt"
  if ! "${trivy[@]}" --quiet --severity CRITICAL --exit-code 1 >/dev/null; then
    echo "FAILED: $name has a CRITICAL vulnerability that can be fixed." >&2
    status=1
  fi
  rm --force "reports/images/$name.tar"
done
exit "$status"
