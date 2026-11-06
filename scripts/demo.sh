#!/usr/bin/env bash
# scripts/demo.sh - run the ReqTainer demonstration on scenario/ end to end.
#
# Works on a copy of scenario/ in demo-output/ (inside the project), so the
# scenario itself is never changed. Needs Bash and Python 3.12; no network.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOL="$ROOT/src/reqtainer.sh"
SCENARIO="$ROOT/scenario"
OUT="$ROOT/demo-output"
COPY="$OUT/scenario"

step() { printf '\n========== %s ==========\n' "$1"; }

# --- checks ------------------------------------------------------------------
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
    echo "error: python3 must be Python 3.12 or newer (found: $(python3 --version 2>&1))" >&2
    exit 2
fi
for f in "$TOOL" "$SCENARIO/README.md" "$SCENARIO/requirements.txt"; do
    [ -e "$f" ] || { echo "error: missing $f (run from a complete extraction)" >&2; exit 2; }
done

# --- fresh copy of the scenario ---------------------------------------------
rm -rf "$COPY"
mkdir -p "$OUT"
cp -r "$SCENARIO" "$COPY"
echo "Working on a copy of scenario/ in demo-output/scenario"

# --- 1. report ----------------------------------------------------------------
step "1. ReqTainer report (README + Python imports)"
# --report exits 1 when it finds a missing dependency, which is expected here.
set +e
bash "$TOOL" --report "$COPY"
report_status=$?
set -e
echo "(exit code $report_status: 1 means missing dependencies were found)"
if [ "$report_status" -ne 1 ]; then
    echo "error: expected exit code 1 from --report on the scenario" >&2
    exit 1
fi

# --- 2. compare with the expected results -----------------------------------
# check only reads files; it runs on the untouched copy, before anything is generated.
step "2. Compare the analysis with scenario/expected.json"
if [ -f "$SCENARIO/expected.json" ]; then
    PYTHONPATH="$ROOT/src" python3 -m reqtainer check "$COPY" --format json \
        > "$OUT/check.json" 2>/dev/null || true
    python3 - "$OUT/check.json" "$SCENARIO/expected.json" <<'PY'
import json, sys
actual = json.load(open(sys.argv[1]))
expected = json.load(open(sys.argv[2]))["expected_reqtainer_check"]
fields = ["files_scanned", "external", "used", "missing", "possibly_unused",
          "warnings", "note", "local_modules"]
bad = [f for f in fields if actual.get(f) != expected.get(f)]
for f in fields:
    print(f"  {f:<16} {'matches' if f not in bad else 'DIFFERENT'}")
if bad:
    sys.exit("error: check output differs from expected.json")
print("  All compared fields match expected.json (repo and declared_sources are path-dependent and not compared).")
PY
else
    echo "scenario/expected.json not found; skipped."
fi

# --- 3. requirements.txt -------------------------------------------------------
step "3. Generate requirements.txt"
bash "$TOOL" --generate-reqs "$COPY" --force
echo
echo "--- before (scenario/requirements.txt) ---"
cat "$SCENARIO/requirements.txt"
echo "--- after (generated) ---"
cat "$COPY/requirements.txt"

# --- 4. Dockerfile --------------------------------------------------------------
step "4. Generate Dockerfile"
bash "$TOOL" --generate-docker "$COPY" --force
echo
echo "--- before (scenario/Dockerfile) ---"
cat "$SCENARIO/Dockerfile"
echo "--- after (generated) ---"
cat "$COPY/Dockerfile"

# --- 5. documented limitation ----------------------------------------------
step "5. Known limitation (case C03)"
if grep -qx 'PIL' "$COPY/requirements.txt"; then
    cat <<'TXT'
The generated requirements.txt contains "PIL". PIL is the import name of the
Pillow package; ReqTainer works offline and has no import-to-package mapping,
so it reports PIL as missing and Pillow as possibly unused (see the note in
the report). "PIL" is not installable: change it to "Pillow" before building.
This is limitation C03 in docs/scenario.md; the build and run with that fix
are recorded in docs/reqtainer-log.md.
TXT
else
    echo "No PIL line in the generated requirements.txt."
fi

step "Done"
echo "Generated files: demo-output/scenario/requirements.txt and demo-output/scenario/Dockerfile"
