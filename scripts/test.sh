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



# Bash tests
if [ ! -f "$REQTAINER" ]; then
    echo "Cannot find $REQTAINER" >& 2
    exit 1
fi

PASSED="0"
FAILED="0"
FAILED_TESTS=()

OUT="$TEMP_ROOT/stdout"
ERR="$TEMP_ROOT/stderr"
RUN_DIR="$TEMP_ROOT/cwd"
# Temporary working directory created for tests.
mkdir -p "$RUN_DIR"

STATUS="0"
CASE_OK="0"
CASE_MSG=""
CASE_DIR=""
REPO=""

# Runs reqtainer.sh with the arguments passed to this function.
# Captures output to OUT and ERR, and the status too.
# reqtainer.sh's overwrite prompts must not wait for input.
rt() {
    (cd "$RUN_DIR" && bash "$REQTAINER" "$@") > "$OUT" 2> "$ERR" </dev/null
    STATUS=$?
}

# Below are some helper functions for what's basically assertions.

# Record a failed check for the current case, with the message being the input to this function.
fail() {
    CASE_OK="1"
    CASE_MSG+=" $1"$'\n'
}

# Expects a status. If recorded status differs from expected, a fail is recorded.
expect_status() {
    [ "$STATUS" -eq "$1" ] || fail "expected exit code $1, got $STATUS"
}

# Expects a file ($1) and search string ($2). Fails if string is not in the file.
expect_contains() {
    grep -qF -- "$2" "$1" || fail "expected $(basename "$1") to contain: $2"
}

# The above function but negated.
expect_not_contains() {
    ! grep -qF -- "$2" "$1" || fail "expected $(basename "$1") not to contain: $2"
}

# Expects two things to be equal.
expect_equal() {
    [ "$1" = "$2" ] || fail "expected '$2', got '$1'"
}

# Expects a file to not start with search string ($2) on any line. Fails otherwise.
expect_no_line_starting() {
    ! grep -q "^$2" "$1" || fail "expected no line starting with '$2' in $(basename "$1")"
}
