#!/usr/bin/env bash
# Install local Python and Node dependencies for Phase 1 development.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "==> Backend dependencies"
python3 -m venv "${ROOT_DIR}/backend/.venv"
# shellcheck disable=SC1091
source "${ROOT_DIR}/backend/.venv/bin/activate"
pip install --upgrade pip
pip install -r "${ROOT_DIR}/backend/requirements.txt"
deactivate

echo "==> AI service dependencies"
python3 -m venv "${ROOT_DIR}/ai-service/.venv"
# shellcheck disable=SC1091
source "${ROOT_DIR}/ai-service/.venv/bin/activate"
pip install --upgrade pip
pip install -r "${ROOT_DIR}/ai-service/requirements.txt"
deactivate

echo "==> Frontend dependencies"
(cd "${ROOT_DIR}/frontend" && npm install)

echo "Done."
