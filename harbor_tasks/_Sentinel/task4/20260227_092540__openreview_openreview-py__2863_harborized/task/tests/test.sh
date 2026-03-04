#!/usr/bin/env bash
# Harbor reward safety net — fires on ANY exit (including set -e).
# Only writes if no reward file exists yet (never overwrites LLM logic).
_dflt_reward() { local rc=$?; mkdir -p /logs/verifier; if [ ! -f /logs/verifier/reward.txt ]; then if [ $rc -eq 0 ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi; fi; }
trap _dflt_reward EXIT
set -e
cd /app

echo "=== Verifying fix for handling missing reviewer/area chair groups ==="

# Test 1: Verify setup_ae_matching.py uses safe get_group for previous_ae
echo "Checking setup_ae_matching.py..."

AE_FILE="openreview/arr/management/setup_ae_matching.py"

# Check that we use openreview.tools.get_group for Area_Chairs fetching (not direct client.get_group)
if grep -q 'previous_ae = openreview.tools.get_group(client_v1' "$AE_FILE" && \
   grep -q 'previous_ae = openreview.tools.get_group(client,' "$AE_FILE"; then
    echo "  [PASS] setup_ae_matching.py uses openreview.tools.get_group for previous_ae"
else
    echo "  [FAIL] setup_ae_matching.py should use openreview.tools.get_group for previous_ae"
    exit 1
fi

# Check that we have a None check for previous_ae that continues to next submission
if grep -q 'if previous_ae is None' "$AE_FILE"; then
    echo "  [PASS] setup_ae_matching.py has None check for previous_ae"
else
    echo "  [FAIL] setup_ae_matching.py should check if previous_ae is None and skip"
    exit 1
fi

# Test 2: Verify setup_reviewer_matching.py uses safe get_group
echo "Checking setup_reviewer_matching.py..."

REV_FILE="openreview/arr/management/setup_reviewer_matching.py"

# Check that we use openreview.tools.get_group for parent Reviewers group
if grep -q 'previous_parent_reviewers = openreview.tools.get_group(client_v1' "$REV_FILE" && \
   grep -q 'previous_parent_reviewers = openreview.tools.get_group(client,' "$REV_FILE"; then
    echo "  [PASS] setup_reviewer_matching.py uses openreview.tools.get_group for previous_parent_reviewers"
else
    echo "  [FAIL] setup_reviewer_matching.py should use openreview.tools.get_group for previous_parent_reviewers"
    exit 1
fi

# Check that we have a None check for previous_parent_reviewers
if grep -q 'if previous_parent_reviewers is None\|if previous_reviewers is None\|previous_parent_reviewers is None' "$REV_FILE"; then
    echo "  [PASS] setup_reviewer_matching.py has None check for reviewers groups"
else
    echo "  [FAIL] setup_reviewer_matching.py should check if reviewers groups are None"
    exit 1
fi

echo ""
echo "=== All checks passed ==="

# Write Harbor reward file
mkdir -p /logs/verifier
echo 1 > /logs/verifier/reward.txt
exit 0
