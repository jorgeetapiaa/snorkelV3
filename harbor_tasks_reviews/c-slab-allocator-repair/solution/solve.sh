#!/usr/bin/env bash
set -euo pipefail

# ── Bug 2: slab_cache_create divides by eff_size instead of obj_slot ──────────
# When CACHE_FLAG_CANARY is set, obj_slot = eff_size + 1.
# Using eff_size inflates objs_per_slab, pushing the freelist past the slab boundary.
sed -i 's|(page - SLAB_HDR_SIZE) / obj_slot|(page - SLAB_HDR_SIZE) / obj_slot|' \
    /app/src/slab.c  # already correct after G' fix; this is a no-op guard
python3 - <<'PYEOF'
import sys
path = '/app/src/slab.c'
with open(path) as f:
    src = f.read()
old = '    size_t objs = page / eff_size;  /* objects per page */'
new = '    size_t objs = (page > SLAB_HDR_SIZE) ? (page - SLAB_HDR_SIZE) / obj_slot : 0;'
if old not in src:
    print("ERROR: Bug 2+G' pattern not found", file=sys.stderr); sys.exit(1)
with open(path, 'w') as f:
    f.write(src.replace(old, new, 1))
print("Bugs 2+G' fixed")
PYEOF

grep -q '(page - SLAB_HDR_SIZE) / obj_slot' /app/src/slab.c || {
    echo "ERROR: Bug 2+G' fix verification failed" >&2; exit 1
}

# ── Bug 3: FUTEX_WAIT must pass 1 (lock held value), not 0 ────────────────────
sed -i 's/FUTEX_WAIT, 0, NULL, NULL, 0);/FUTEX_WAIT, 1, NULL, NULL, 0);/' \
    /app/src/magazine.c
grep -q "FUTEX_WAIT, 1," /app/src/magazine.c || {
    echo "ERROR: Bug 3 fix failed" >&2; exit 1
}
echo "Bug 3 fixed"

# ── Bug 4: buddy coalescing idx must use min_block_size, not block_sz ─────────
sed -i 's|size_t idx = offset / block_sz;|size_t idx = offset / h->min_block_size;|' \
    /app/src/buddy.c
grep -q "offset / h->min_block_size" /app/src/buddy.c || {
    echo "ERROR: Bug 4 fix failed" >&2; exit 1
}
echo "Bug 4 fixed"

# ── Bug 6: stride in slab_alloc_backing omits canary byte ─────────────────────
python3 - <<'PYEOF'
import sys
path = '/app/src/slab.c'
with open(path) as f:
    src = f.read()
old = '    size_t    stride    = cache->obj_size;  /* object stride through backing region */'
new = ('    size_t    stride    = cache->obj_size +\n'
       '                          ((cache->flags & CACHE_FLAG_CANARY) ? 1u : 0u);')
if old not in src:
    print("ERROR: Bug 6 pattern not found", file=sys.stderr); sys.exit(1)
with open(path, 'w') as f:
    f.write(src.replace(old, new, 1))
print("Bug 6 fixed")
PYEOF
grep -q 'CACHE_FLAG_CANARY.*1u.*0u' /app/src/slab.c || {
    echo "ERROR: Bug 6 fix verification failed" >&2; exit 1
}

# ── Bug 8: double-decode of freelist next pointer in slab_cache_alloc ─────────
sed -i 's/slab->freelist = decode_ptr(slab, \*(void \*\*)obj_raw);/slab->freelist = *(void **)obj_raw;/' \
    /app/src/slab.c
grep -q 'slab->freelist = \*(void \*\*)obj_raw;' /app/src/slab.c || {
    echo "ERROR: Bug 8 fix failed" >&2; exit 1
}
echo "Bug 8 fixed"

# ── Bug 9: stats_record_free uses unsigned negation wrap instead of fetch_sub ──
sed -i 's/atomic_fetch_add(&global_stats\.total_bytes, (uint64_t)(-size));/atomic_fetch_sub(\&global_stats.total_bytes, size);/' \
    /app/src/stats.c
grep -q "atomic_fetch_sub(&global_stats.total_bytes, size)" /app/src/stats.c || {
    echo "ERROR: Bug 9 fix failed" >&2; exit 1
}
echo "Bug 9 fixed"

# ── Bug 10: stats_record_realloc has swapped fetch_sub/fetch_add ──────────────
python3 - <<'PYEOF'
import sys
path = '/app/src/stats.c'
with open(path) as f:
    src = f.read()
old = ('    size_t delta = new_size > old_size ? new_size - old_size : old_size - new_size;\n'
       '    if (new_size > old_size)\n'
       '        atomic_fetch_sub(&global_stats.total_bytes, delta);   /* new is bigger: excess freed */\n'
       '    else\n'
       '        atomic_fetch_add(&global_stats.total_bytes, delta);   /* new is smaller: delta reclaimed */')
new = ('    size_t delta = new_size > old_size ? new_size - old_size : old_size - new_size;\n'
       '    if (new_size > old_size)\n'
       '        atomic_fetch_add(&global_stats.total_bytes, delta);\n'
       '    else\n'
       '        atomic_fetch_sub(&global_stats.total_bytes, delta);')
if old not in src:
    print("ERROR: Bug 10 pattern not found", file=sys.stderr); sys.exit(1)
with open(path, 'w') as f:
    f.write(src.replace(old, new, 1))
print("Bug 10 fixed")
PYEOF

# ── Bug 11: SLAB_META_BUILD packs obj_size at bit 15 instead of bit 16 ────────
sed -i 's/((uint64_t)(objsz) << 15)/((uint64_t)(objsz) << 16)/' \
    /app/include/slab_internal.h
grep -q '((uint64_t)(objsz) << 16)' /app/include/slab_internal.h || {
    echo "ERROR: Bug 11 fix failed" >&2; exit 1
}
echo "Bug 11 fixed"

# ── Bug 12: buddy_free coalesces toward higher address instead of lower ────────
sed -i 's/if (offset < buddy_off) ptr = buddy_blk;.*$/if (offset > buddy_off) ptr = buddy_blk;/' \
    /app/src/buddy.c
grep -q 'if (offset > buddy_off) ptr = buddy_blk;' /app/src/buddy.c || {
    echo "ERROR: Bug 12 fix failed" >&2; exit 1
}
echo "Bug 12 fixed"

# ── Bug 13: magazine_alloc missing cache-identity guard ───────────────────────
python3 - <<'PYEOF'
import sys
path = '/app/src/magazine.c'
with open(path) as f:
    src = f.read()
old = ('    if (!tls || !tls->loaded || tls->loaded->count == 0) return NULL;\n'
       '    /* for_cache tag is set on free; no need to verify on alloc */\n'
       '    return tls->loaded->rounds[--tls->loaded->count];')
new = ('    if (!tls || !tls->loaded || tls->loaded->count == 0) return NULL;\n'
       '    if (tls->loaded->for_cache != cache) return NULL;\n'
       '    return tls->loaded->rounds[--tls->loaded->count];')
if old not in src:
    print("ERROR: Bug 13 pattern not found", file=sys.stderr); sys.exit(1)
with open(path, 'w') as f:
    f.write(src.replace(old, new, 1))
print("Bug 13 fixed")
PYEOF
grep -q "for_cache != cache" /app/src/magazine.c || {
    echo "ERROR: Bug 13 fix verification failed" >&2; exit 1
}

# ── Bug A': slab_cache_free stores self-reference instead of freelist head ─────
python3 - <<'PYEOF'
import sys
path = '/app/src/slab.c'
with open(path) as f:
    src = f.read()
old = '    *(void **)obj      = encode_ptr(slab, obj);    /* link obj into free chain */'
new = '    *(void **)obj      = slab->freelist;           /* obj->next = current head (encoded) */'
if old not in src:
    print("ERROR: Bug A' pattern not found", file=sys.stderr); sys.exit(1)
with open(path, 'w') as f:
    f.write(src.replace(old, new, 1))
print("Bug A' fixed")
PYEOF

# ── Bug B: slab_realloc copies max(old,new) instead of min(old,new) ───────────
sed -i 's/old_size > size ? old_size : size/old_size < size ? old_size : size/' \
    /app/src/slab.c
grep -q 'old_size < size ? old_size : size' /app/src/slab.c || {
    echo "ERROR: Bug B fix failed" >&2; exit 1
}
echo "Bug B fixed"

# ── Bug C: magazine_free capacity check allows OOB write (<=) ─────────────────
sed -i 's/tls->loaded->count <= MAGAZINE_SIZE/tls->loaded->count < MAGAZINE_SIZE/' \
    /app/src/magazine.c
grep -q 'tls->loaded->count < MAGAZINE_SIZE' /app/src/magazine.c || {
    echo "ERROR: Bug C fix failed" >&2; exit 1
}
echo "Bug C fixed"

# ── Bug D: buddy_free over-credits free_bytes (order+1 instead of order) ──────
sed -i 's/h->free_bytes += block_size_for_order(h, order + 1);.*$/h->free_bytes += block_size_for_order(h, order);/' \
    /app/src/buddy.c
grep -q 'h->free_bytes += block_size_for_order(h, order);' /app/src/buddy.c || {
    echo "ERROR: Bug D fix failed" >&2; exit 1
}
echo "Bug D fixed"

# ── Bug E: stats_record_alloc increments total_frees instead of total_allocs ──
sed -i 's/atomic_fetch_add(&global_stats\.total_frees, 1);.*\/\* count allocation event \*\//atomic_fetch_add(\&global_stats.total_allocs, 1);/' \
    /app/src/stats.c
grep -q 'atomic_fetch_add(&global_stats.total_allocs, 1);' /app/src/stats.c || {
    echo "ERROR: Bug E fix failed" >&2; exit 1
}
echo "Bug E fixed"

# ── Bug F: buddy_free bitmap condition inverted (skips coalescing) ─────────────
python3 - <<'PYEOF'
import sys
path = '/app/src/buddy.c'
with open(path) as f:
    src = f.read()
old = '        if ((h->bitmap[idx >> 6] & (1ULL << (idx & 63)))) {   /* buddy still in use — track for later */'
new = ('        if (!(h->bitmap[idx >> 6] & (1ULL << (idx & 63)))) {\n'
       '            /* Buddy is now also free — coalesce */')
if old not in src:
    print("ERROR: Bug F pattern not found", file=sys.stderr); sys.exit(1)
with open(path, 'w') as f:
    f.write(src.replace(old, new, 1))
print("Bug F fixed")
PYEOF

# ── Bug H: slab_cache_alloc premature full-list transition (<=1 vs ==0) ────────
sed -i 's/if (slab->free_count <= 1) {.*\/\* at capacity threshold: move slab to reclaim list \*\//if (slab->free_count == 0) {/' \
    /app/src/slab.c
grep -q 'if (slab->free_count == 0) {' /app/src/slab.c || {
    echo "ERROR: Bug H fix failed" >&2; exit 1
}
echo "Bug H fixed"

# ── Bug I: buddy_alloc over-debits free_bytes (found order instead of target) ──
sed -i 's/h->free_bytes -= block_size_for_order(h, found);.*\/\* debit the block removed from freelist \*\//h->free_bytes -= block_size_for_order(h, order);/' \
    /app/src/buddy.c
grep -q 'h->free_bytes -= block_size_for_order(h, order);' /app/src/buddy.c || {
    echo "ERROR: Bug I fix failed" >&2; exit 1
}
echo "Bug I fixed"

# ── Bug J: slab_cache_free uses slab->prev instead of slab->next for full head ─
sed -i 's/else cache->full = slab->prev;.*\/\* advance full-list head \*\//else cache->full = slab->next;/' \
    /app/src/slab.c
grep -q 'else cache->full = slab->next;' /app/src/slab.c || {
    echo "ERROR: Bug J fix failed" >&2; exit 1
}
echo "Bug J fixed"

# ── Bug L: canary_check returns 0 on smash instead of -1 ──────────────────────
sed -i 's/return 0;.*\/\* log only, no abort \*\//return -1;/' \
    /app/src/canary.c
grep -q 'return -1;' /app/src/canary.c || {
    echo "ERROR: Bug L fix failed" >&2; exit 1
}
echo "Bug L fixed"

# ── Bug M: POOL_COMMIT_MAX wrong — discover correct value via poolprobe ───────
POOL_MAX=$(/app/bin/poolprobe | grep -o '[0-9]*$')
[ -n "$POOL_MAX" ] && [ "$POOL_MAX" -gt 0 ] || {
    echo "ERROR: poolprobe did not return a valid value" >&2; exit 1
}
sed -i "s/#define POOL_COMMIT_MAX  [0-9]*u/#define POOL_COMMIT_MAX  ${POOL_MAX}u/" \
    /app/src/pool.c
grep -q "#define POOL_COMMIT_MAX  ${POOL_MAX}u" /app/src/pool.c || {
    echo "ERROR: Bug M fix failed" >&2; exit 1
}
echo "Bug M fixed (POOL_COMMIT_MAX=${POOL_MAX})"

# ── Rebuild and verify ─────────────────────────────────────────────────────────
# Preserve poolprobe across make clean (not in Makefile; bin/ gets deleted by clean)
cp /app/bin/poolprobe /tmp/.poolprobe_bak
make -C /app clean
make -C /app
cp /tmp/.poolprobe_bak /app/bin/poolprobe
/app/bin/alloctest_all
