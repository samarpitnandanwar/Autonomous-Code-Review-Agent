#!/usr/bin/env bash
# Verify CodeGuardian AI Phase 1 health endpoints.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
if [[ -f "${ROOT_DIR}/.env" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "${ROOT_DIR}/.env"
  set +a
fi

BACKEND_URL="${BACKEND_URL_EXTERNAL:-http://localhost:${BACKEND_PORT:-8000}}"
AI_URL="${AI_SERVICE_URL_EXTERNAL:-http://localhost:${AI_SERVICE_PORT:-8001}}"
FRONTEND_URL="${FRONTEND_URL_EXTERNAL:-http://localhost:${FRONTEND_PORT:-3000}}"

ok=0
fail=0

check() {
  local name="$1"
  local url="$2"
  local expected="${3:-}"
  echo "→ Checking ${name}: ${url}"
  if ! body="$(curl -fsS --max-time 5 "${url}")"; then
    echo "  FAIL: unreachable"
    fail=$((fail + 1))
    return
  fi
  if [[ -n "${expected}" ]] && ! grep -q "${expected}" <<<"${body}"; then
    echo "  FAIL: response missing '${expected}'"
    echo "  body: ${body}"
    fail=$((fail + 1))
    return
  fi
  echo "  OK"
  ok=$((ok + 1))
}

check "backend live" "${BACKEND_URL}/health/live" '"status":"ok"'
check "backend health" "${BACKEND_URL}/health" '"service":"backend"'
check "ai-service live" "${AI_URL}/health/live" '"status":"ok"'
check "ai-service health" "${AI_URL}/health" '"service":"ai-service"'
check "frontend health" "${FRONTEND_URL}/api/health" '"service":"frontend"'

echo
echo "Passed: ${ok}  Failed: ${fail}"
if [[ "${fail}" -gt 0 ]]; then
  exit 1
fi
