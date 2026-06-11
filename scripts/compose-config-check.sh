#!/usr/bin/env bash
#
# compose-config-check.sh — smoke check for docker-compose.yml.
#
# This repo's docker-compose.yml references sibling repos (../ai-job-aggregator,
# ../mcp-erp-server, ../ai-agents-framework) for `build:` contexts and `env_file:`.
# Those siblings are NOT part of this repo, so a bare `docker compose config` here
# fails on missing paths. To validate THIS file standalone, we copy it into a temp
# directory and create minimal stubs at the relative locations it expects, then ask
# the real Docker Compose parser to fully resolve/validate the spec.
#
# It verifies:
#   * the YAML is a valid Compose Spec file (parses, merges, interpolates),
#   * there is no obsolete top-level `version:` key,
#   * every referenced build context / env_file path is resolvable,
#   * the Gateway port is bound to loopback only (127.0.0.1), never 0.0.0.0.
#
# Exit non-zero on any failure. Requires: docker (with the compose plugin).

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="${REPO_ROOT}/docker-compose.yml"

if [[ ! -f "${COMPOSE_FILE}" ]]; then
  echo "FAIL: ${COMPOSE_FILE} not found" >&2
  exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "FAIL: 'docker compose' is not available on PATH" >&2
  exit 1
fi

# Sibling repos referenced by docker-compose.yml (relative to the repo root).
SIBLINGS=(ai-job-aggregator mcp-erp-server ai-agents-framework)

WORKDIR="$(mktemp -d)"
trap 'rm -rf "${WORKDIR}"' EXIT

# Mirror the on-disk layout: <workdir>/repo/docker-compose.yml with stub siblings
# at <workdir>/<sibling> so that ../<sibling> resolves from the compose file.
mkdir -p "${WORKDIR}/repo"
cp "${COMPOSE_FILE}" "${WORKDIR}/repo/docker-compose.yml"

for s in "${SIBLINGS[@]}"; do
  mkdir -p "${WORKDIR}/${s}"
  : > "${WORKDIR}/${s}/.env"
  printf 'FROM busybox\n' > "${WORKDIR}/${s}/Dockerfile"
done

echo "==> Validating Compose spec (docker compose config) ..."
RESOLVED="$(docker compose -f "${WORKDIR}/repo/docker-compose.yml" config)"
echo "    OK: spec parses and all build/env_file paths resolve."

echo "==> Checking the Gateway is bound to loopback only ..."
# `docker compose config` renders each published port as a `host_ip:` field.
if echo "${RESOLVED}" | grep -E 'host_ip:\s*"?0\.0\.0\.0"?' >/dev/null 2>&1; then
  echo "FAIL: a service is published on 0.0.0.0 — the Gateway must stay on 127.0.0.1." >&2
  exit 1
fi
if ! echo "${RESOLVED}" | grep -E 'host_ip:\s*"?127\.0\.0\.1"?' >/dev/null 2>&1; then
  echo "FAIL: expected the openclaw Gateway port bound to host_ip 127.0.0.1 (loopback)." >&2
  exit 1
fi
echo "    OK: only loopback (127.0.0.1) host bindings found."

echo "==> Checking obsolete top-level 'version:' key is absent ..."
if grep -E '^version:' "${COMPOSE_FILE}" >/dev/null 2>&1; then
  echo "FAIL: docker-compose.yml has an obsolete top-level 'version:' key." >&2
  exit 1
fi
echo "    OK: no obsolete version key."

echo "PASS: docker-compose.yml is a valid, loopback-only Compose spec."
