#!/usr/bin/env bash
# Milestone 2 oracle: write diagnosis.json and the fragmentation-demonstrating
# C file alongside the existing check_alloc.c.
set -euo pipefail
export PYTHONHASHSEED=0

python3 - <<'PY'
import json
import re
from pathlib import Path

src = Path("/app/data/alloc/coalesce.c").read_text().splitlines()
line_no = next(
    (i + 1 for i, ln in enumerate(src) if re.search(r"intra\s*>>\s*1", ln)),
    None,
)
if line_no is None:
    raise SystemExit("could not locate the buggy '(intra >> 1)' expression")

diagnosis = {
    "file":             "alloc/coalesce.c",
    "function":         "coalesce_up",
    "line":             line_no,
    "formula_actual":   "(intra >> 1) + tier->base",
    "diverge_condition": "the formula computes floor(intra/2) instead of clearing bit at position level in the intra-tier index, so any freed block whose intra-tier index is greater than 1 produces a parent index that does not equal (block_index - tier->base) & ~(1 << level) + tier->base",
}
Path("/app/diagnosis.json").write_text(json.dumps(diagnosis, indent=2))
print(f"wrote /app/diagnosis.json (line={line_no})")

c_source = '''#include "harness.h"
#include "../alloc/pool.h"

int g_tests_run = 0;
int g_tests_failed = 0;
const char* g_current_case = "<none>";

/* Allocate four hot slots, free the upper sibling pair, then request a
 * level-1 (two-slot) block back from the hot tier.  A correct coalesce
 * returns the merged region whose lower intra is 2; the buggy formula
 * leaves the merged block tagged at the wrong intra-tier index, so the
 * next level-1 allocation aliases a slot that is still in use by an
 * earlier allocation. */
static void check_coalesce_does_not_alias_live_slot(void)
{
    pool_t p;
    void* slots[4];
    int   i;
    void* big;

    ASSERT_EQ_INT(pool_init(&p), 0);
    for (i = 0; i < 4; ++i) {
        slots[i] = alloc_hot(&p);
        ASSERT_TRUE(slots[i] != NULL);
    }
    free_hot(&p, slots[3]);
    free_hot(&p, slots[2]);

    big = pool_alloc(&p, POOL_TIER_HOT, 1);
    ASSERT_TRUE(big != NULL);
    ASSERT_TRUE(big != slots[0]);
    ASSERT_TRUE(big != slots[1]);

    pool_destroy(&p);
}

int main(void)
{
    RUN_CASE(check_coalesce_does_not_alias_live_slot);
    fprintf(stderr, "ran=%d failed=%d\\n", g_tests_run, g_tests_failed);
    return g_tests_failed == 0 ? 0 : 1;
}
'''

target_dir = Path("/app/data") / "selftest"
target_dir.mkdir(exist_ok=True)
test_path = target_dir / "check_coalesce.c"
test_path.write_text(c_source)
print(f"wrote {test_path}")
PY
