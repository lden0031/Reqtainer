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
# Note that CASE_OK = 1 means a fail, 0 means a pass.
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

# Helper functions for setup.

# Sets up an empty repo for the current case. Path is stored as a global variable defined earlier.
make_repo() {
    REPO="$CASE_DIR/repo"
    mkdir -p "$REPO"
}

# Writes the README.md for the repo.
# Captures input from stdin, pair this with a heredoc (<<) for input.
write_readme() {
    cat > "$REPO/README.md"
}

# Makes reqtainer generate the Dockerfile on the current repo.
gen_docker() {
    rt --generate-docker "$REPO" "$@"
}

# Gets the packages in a generated Dockerfile ($1).
# Packages are located in the line after the RUN apt-get-update line.
# We strip away leading indentation and trailing spaces and \.
get_apt_packages() {
    sed -n '/^RUN apt-get-update/{n;s/^[[:space:]]*//;s/[[:space]]*\\$//;p;}' "$1"
}

# Used to run a testcase.
# First argument should be the name of the testcase, remaining should be test functions.
# Test functions will mutate global variables, which will then be checked.
run_case() {
    local name="$1"
    shift # $1 gets discarded, $2 becomes $1 etc.
    CASE_OK=0
    CASE_MSG=""
    CASE_DIR="$TEMP_ROOT/case_$((PASSED + FAILED))"
    mkdir -p "$CASE_DIR"

    "$@" # Execute the rest of the arguments (excluding the name).

    if [ "$CASE_OK" -eq 0 ]; then
        echo "PASS  $name"
        PASSED=$((PASSED + 1))
    else
        echo "FAIL  $name"
        printf '%s' "$CASE_MSG"
        FAILED=$((FAILED + 1))
        FAILED_TESTS+=("$name")
    fi
}



# --- Bash cases: Arguments and input validation ---
# These represent testcases (prefix t_).

# Run reqtainer with no arguments. We expect exit 2 to be called.
t_no_args() {
    rt
    expect_status 2
}

# Run with --help. We expect all commands to be specified.
t_help_long() {
    rt --help
    expect_status 0
    expect_contains "$OUT" "--report"
    expect_contains "$OUT" "--generate-reqs"
    expect_contains "$OUT" "--generate-docker"
}

# Run with -h. We also expect all commands to be specified.
t_help_short() {
    rt -h
    expect_status 0
    expect_contains "$OUT" "--report"
    expect_contains "$OUT" "--generate-reqs"
    expect_contains "$OUT" "--generate-docker"
}

# Run with an unsupported (unknown) command.
t_unknown_command() {
    rt --HELPME
    expect_status 2
    expect_contains "$ERR" "Unknown command"
}

# Run with a file path as command (invalid).
t_file_path_as_command() {
    touch "$CASE_DIR/something"
    rt "$CASE_DIR/something"
    expect_status 2
    expect_contains "$ERR" "not a file path"
}

# Report without an input repo.
t_missing_repo_report() {
    rt --report
    expect_status 2
    expect_contains "$ERR" "Missing repo"
}

# Generate requirements without an input repo.
t_missing_repo_reqs() {
    rt --generate-reqs
    expect_status 2
    expect_contains "$ERR" "Missing repo"
}

# Generate Dockerfile without an input repo.
t_missing_repo_docker() {
    rt --generate-docker
    expect_status 2
    expect_contains "$ERR" "Missing repo"
}

# Report with a repo path, but that repo doesn't exist.
t_nonexistent_repo() {
    rt --report "$CASE_DIR/nonexistent"
    expect_status 2
    expect_contains "$ERR" "Missing repo"
}



# --- Bash cases: README apt package extraction ---
# We will check these through the generated Dockerfile.

# We expect the Dockerfile to have the file package listed.
t_apt_get_install() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
apt-get install file
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(get_apt_packages "$REPO/Dockerfile")" "file"
}

# We expect the Dockerfile to have the curl package listed. Extraction should allow apt as well instead of just apt-get.
t_apt_install() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
apt install curl
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(get_apt_packages "$REPO/Dockerfile")" "curl"
}

# Extraction should not ignore sudo apt(-get) install.
t_sudo_install() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
sudo apt install curl
sudo apt-get install file
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(get_apt_packages "$REPO/Dockerfile")" "curl file"
}

# Extraction should exclude flags (e.g. -y).
t_extraction_excludes_flags() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
apt-get install -y --no-install-recommends git
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(get_apt_packages "$REPO/Dockerfile")" "git"
}

# Extraction should handle packages placed across multiple lines (separated by \).
t_extraction_multiline() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
apt-get update && apt-get install -y \
    ffmpeg \
    libsm6
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(get_apt_packages "$REPO/Dockerfile")" "ffmpeg libsm6"
}

# Extraction should deduplicate packages and preserve original order.
t_no_duplicates_order() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
apt-get install git file
```

And another one...
```bash
apt-get install curl file
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(get_apt_packages "$REPO/Dockerfile")" "git file curl"
}

# Extraction should ignore subsequent commands and comments (after package(s)) on the same line.
t_ignore_trailing_after_packages() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
apt-get install git file && echo done
apt-get install curl # needed for downloads!
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(get_apt_packages "$REPO/Dockerfile")" "git file curl"
}

# Extraction should ignore packages outside code blocks.
t_ignore_outside_blocks() {
    make_repo
    write_readme << 'EOF'
# Demo
# apt-get install file
# Should ignore above.
```bash
apt-get install git
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(get_apt_packages "$REPO/Dockerfile")" "git"
}

# No packages should lead to the Dockerfile not having installing system packages.
t_no_packages() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
echo SURPRISE
```
EOF
    gen_docker
    expect_status 0
    expect_no_line_starting "$REPO/Dockerfile" "RUN apt-get"
}

# No README should still generate a Dockerfile w/o installing system packages.
t_no_readme() {
    make_repo
    gen_docker
    expect_status 0
    expect_no_line_starting "$REPO/Dockerfile" "RUN apt-get"
    expect_contains "$ERR" "README.md missing"
}



# --- Bash cases: README Python version extraction ---
# We will check these through the generated Dockerfile.

# Extraction should get the Python version from README.
t_python_version_found() {
    make_repo
    write_readme << 'EOF'
# Demo
Requires Python 3.9 because I like it.
EOF
    gen_docker
    expect_status 0
    expect_equal "$(head -n 1 "$REPO/Dockerfile")" "FROM python:3.9-slim"
}

# In case of multiple versions, take the first one.
t_first_python_version() {
    make_repo
    write_readme << 'EOF'
# Demo
this one actually needs python 3.11 i just keep forgetting to update that codeblock
```bash
python3.12 -m pytest
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(head -n 1 "$REPO/Dockerfile")" "FROM python:3.11-slim"
}

# Ignore Python versions that aren't 3. This should default to 3.12.
t_ignore_non_python3() {
    make_repo
    write_readme << 'EOF'
# Demo
I long to see the release of Python 4.0.
```bash
python2.1 -m pytest
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(head -n 1 "$REPO/Dockerfile")" "FROM python:3.12-slim"
}

# No explicit version stated, must default to 3.12.
t_python_version_default() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
python3 -m pytest
```
EOF
    gen_docker
    expect_status 0
    expect_equal "$(head -n 1 "$REPO/Dockerfile")" "FROM python:3.12-slim"
}

# Missing README, must default to 3.12.
t_python_version_no_readme() {
    make_repo
    gen_docker
    expect_status 0
    expect_equal "$(head -n 1 "$REPO/Dockerfile")" "FROM python:3.12-slim"
}



# --- Bash cases: README Python run command extraction ---
# We will check these through the generated Dockerfile.

# Extract the run command and have it in the Dockerfile.
t_run_command_single() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
python -m myapp
```
EOF
    gen_docker
    expect_status 0
    expect_contains "$REPO/Dockerfile" 'CMD ["python", "-m", "myapp"]'
}

# Extract the run command (with arguments) and have it in the Dockerfile.
t_run_command_multiple_args() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
python -m myapp --input input
```
EOF
    gen_docker
    expect_status 0
    expect_contains "$REPO/Dockerfile" 'CMD ["python", "-m", "myapp", "--input", "input"]'
}

# No run command should leave a comment (instead of a CMD) in the Dockerfile.
t_run_command_none() {
    make_repo
    write_readme << 'EOF'
# There's nothing here?!
EOF
    gen_docker
    expect_status 0
    expect_no_line_starting "$REPO/Dockerfile" "CMD"
    expect_contains "$REPO/Dockerfile" "# CMD"
}

# Multiple run commands should leave a comment (instead of a CMD) in the Dockerfile.
t_run_command_ambiguous() {
    make_repo
    write_readme << 'EOF'
# Demo
```bash
python -m myapp.server
```

```bash
python -m myapp.worker
```
EOF
    gen_docker
    expect_status 0
    expect_no_line_starting "$REPO/Dockerfile" "CMD"
    expect_contains "$REPO/Dockerfile" "# CMD"
}

# Ignore venv, pip install and pytest.
t_run_command_ignore_tools() {
make_repo
    write_readme << 'EOF'
# Demo
```bash
python3.12 -m venv .venv
source venv/bin/activate

python3.12 -m pip install -r requirements.txt
python3.12 -m pytest
python3.12 -m myapp
```
EOF
    gen_docker
    expect_status 0
    expect_contains "$REPO/Dockerfile" 'CMD ["python", "-m", "myapp"]'
}



# --- Bash cases: --generate-docker overwriting ---
# We will check these through the generated Dockerfile.

# Disallow overwriting of Dockerfile (we will not be able to prompt it from here, so just refuse outright).
t_docker_refuses_overwrite() {
    make_repo
    echo "This exists." > "$REPO/Dockerfile"
    gen_docker
    expect_status 2
    expect_equal "$(cat "$REPO/Dockerfile")" "This exists."
}

# Overwrites Dockerfile if forced, with --force.
t_docker_forces_overwrite_long() {
    make_repo
    echo "This exists." > "$REPO/Dockerfile"
    gen_docker --force
    expect_status 0
    expect_equal "$(head -n 1 "$REPO/Dockerfile")" "FROM python:3.12-slim"
}

# Overwrites Dockerfile if forced, with -f.
t_docker_forces_overwrite_short() {
    make_repo
    echo "This exists." > "$REPO/Dockerfile"
    gen_docker -f
    expect_status 0
    expect_equal "$(head -n 1 "$REPO/Dockerfile")" "FROM python:3.12-slim"
}



# --- Bash cases: --generate-reqs ---
# This acts as a wrapper to call the Python side of the tool.
# Main testing of this should have been done in pytest, so these will be less exhaustive.

# requirements.txt should contain the package listed in the import.
t_reqs_created() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    rt --generate-reqs "$REPO"
    expect_status 0
    expect_contains "$REPO/requirements.txt" "requests"
}

# Disallow overwriting of requirements.txt. No prompting, so just refuse.
t_reqs_refuses_overwrite() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    echo "# Exists." > "$REPO/requirements.txt"
    rt --generate-reqs "$REPO"
    expect_status 2
    expect_equal "$REPO/requirements.txt" "# Exists."
}

# Force overwriting, using --force.
t_reqs_force_long() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    echo "# Exists." > "$REPO/requirements.txt"
    rt --generate-reqs "$REPO" --force
    expect_status 0
    expect_contains "$REPO/requirements.txt" "requests"
}

# Force overwriting, using -f.
t_reqs_force_short() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    echo "# Exists." > "$REPO/requirements.txt"
    rt --generate-reqs "$REPO" -f
    expect_status 0
    expect_contains "$REPO/requirements.txt" "requests"
}



# --- Bash cases: --report ---
# These testcases only test for the Bash side, ignoring the Python side.
# Main testing of the Python part should have been done in pytest.

# Output should contain a README REQUIREMENTS and PYTHON PACKAGES section.
t_report_sections_structure() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    echo "requests" > "$REPO/requirements.txt"

    rt --report "$REPO"
    expect_status 0
    expect_contains "$OUT" "README REQUIREMENTS"
    expect_contains "$OUT" "Python version: unknown"
    expect_contains "$OUT" "PYTHON PACKAGES"
}

# Output should correctly report the packages found.
t_report_packages() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    echo "requests" > "$REPO/requirements.txt"
    write_readme << 'EOF'
# Demo
```bash
apt-get install -y file curl git
```
EOF

    rt --report "$REPO"
    expect_status 0
    expect_contains "$OUT" "Found: file, curl, git (3 found)"
}

# Output should report the Python version.
t_report_version() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    echo "requests" > "$REPO/requirements.txt"
    write_readme << 'EOF'
# Demo
```bash
python3.13 -m pytest
```
EOF

    rt --report "$REPO"
    expect_status 0
    expect_contains "$OUT" "Python version: 3.13"
}

# Output should report the Python version couldn't be found.
t_report_no_version() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    echo "requests" > "$REPO/requirements.txt"
    write_readme << 'EOF'
# Demo
```bash
python3 -m pytest
```
EOF

    rt --report "$REPO"
    expect_status 0
    expect_contains "$OUT" "Python version: unknown"
    expect_contains "$OUT" "Could not be found from README.md"
}

# Output should indicate there's no README.
t_report_no_readme() {
    make_repo
    echo "import requests" > "$REPO/app.py"
    echo "requests" > "$REPO/requirements.txt"

    rt --report "$REPO"
    expect_status 0
    expect_contains "$OUT" "Python version: unknown"
    expect_contains "$OUT" "README.md is missing"
}
