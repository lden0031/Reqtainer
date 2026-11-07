#!/usr/bin/env bash
set -u
set -o pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REQTAINER="${REQTAINER:-$ROOT/src/reqtainer.sh}"
PYTHON="${PYTHON:-python3}"

# Temporary directory for testing and cleanup after.
TEMP_ROOT="$(mktemp -d)"
trap '[[ -d "$TEMP_ROOT" ]] && rm -rf "$TEMP_ROOT"' EXIT



# Python tests
# We'll do this inside a virtual environment we create.
"$PYTHON" -m venv "$TEMP_ROOT/venv"
source "$TEMP_ROOT/venv/bin/activate"

echo "Installing pytest..."
if ! "$PYTHON" -m pip install --quiet pytest==8.3.5; then
    echo "Could not install pytest==8.3.5" >& 2
    exit 1
fi

echo "Running pytest..."
PYTEST_STATUS="0"
(cd "$ROOT" && "$PYTHON" -m pytest) || PYTEST_STATUS=$?
