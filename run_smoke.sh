#!/bin/bash
# Run the smoke tests, then publish the result.
# Usage: ./run_smoke.sh dev-137

cd "$(dirname "$0")" || exit 1
source .venv/bin/activate || exit 1

# Build name: first argument, else TRUCKME_BUILD, else "unknown"
BUILD="${1:-${TRUCKME_BUILD:-unknown}}"

# Remove the last results so an old report can never be published by mistake
mkdir -p reports
rm -f reports/report.html reports/pytest.log

pytest -v -s --html=reports/report.html --self-contained-html 2>&1 | tee reports/pytest.log
TEST_RESULT=${PIPESTATUS[0]}   # pytest's own result (not tee's)

# Publish failed runs too: they belong in the history
python3 scripts/publish_report.py --build "$BUILD" || exit 1

exit "$TEST_RESULT"
