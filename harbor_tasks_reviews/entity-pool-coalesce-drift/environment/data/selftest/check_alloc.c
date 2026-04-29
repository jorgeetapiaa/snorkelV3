#include "harness.h"

#include "../alloc/pool.h"
#include "../alloc/buddy.h"

int g_tests_run = 0;
int g_tests_failed = 0;
const char* g_current_case = "<none>";

static void test_pool_init_returns_zero(void)
{
    pool_t p;
    ASSERT_EQ_INT(pool_init(&p), 0);
    pool_destroy(&p);
}

static void test_pool_init_then_destroy_no_crash(void)
{
    pool_t p;
    pool_init(&p);
    pool_destroy(&p);
    ASSERT_TRUE(1);
}

static void test_alloc_hot_returns_non_null(void)
{
    pool_t p;
    void* a;
    pool_init(&p);
    a = alloc_hot(&p);
    ASSERT_TRUE(a != NULL);
    pool_destroy(&p);
}

static void test_alloc_warm_returns_non_null(void)
{
    pool_t p;
    void* a;
    pool_init(&p);
    a = pool_alloc(&p, POOL_TIER_WARM, 0);
    ASSERT_TRUE(a != NULL);
    pool_destroy(&p);
}

static void test_alloc_cold_returns_non_null(void)
{
    pool_t p;
    void* a;
    pool_init(&p);
    a = pool_alloc(&p, POOL_TIER_COLD, 0);
    ASSERT_TRUE(a != NULL);
    pool_destroy(&p);
}

static void test_alloc_hot_writeable(void)
{
    pool_t p;
    char* a;
    pool_init(&p);
    a = (char*) alloc_hot(&p);
    ASSERT_TRUE(a != NULL);
    a[0] = 0x42;
    a[POOL_SLOT_BYTES - 1] = 0x24;
    ASSERT_EQ_INT((unsigned char)a[0], 0x42);
    ASSERT_EQ_INT((unsigned char)a[POOL_SLOT_BYTES - 1], 0x24);
    pool_destroy(&p);
}

static void test_alloc_hot_pointer_in_hot_arena(void)
{
    pool_t p;
    char* a;
    char* base;
    pool_init(&p);
    a = (char*) alloc_hot(&p);
    base = (char*) p.tier[POOL_TIER_HOT].arena;
    ASSERT_TRUE(a >= base);
    ASSERT_TRUE(a < base + POOL_TIER_SLOTS_HOT * POOL_SLOT_BYTES);
    pool_destroy(&p);
}

static void test_two_hot_allocs_distinct(void)
{
    pool_t p;
    void* a; void* b;
    pool_init(&p);
    a = alloc_hot(&p);
    b = alloc_hot(&p);
    ASSERT_TRUE(a != NULL);
    ASSERT_TRUE(b != NULL);
    ASSERT_TRUE(a != b);
    pool_destroy(&p);
}

static void test_alloc_pair_no_overlap(void)
{
    pool_t p;
    char* a; char* b;
    pool_init(&p);
    a = (char*) alloc_hot(&p);
    b = (char*) alloc_hot(&p);
    /* Slot bytes apart (assuming neighbouring slots in arena order). */
    ASSERT_TRUE((b - a) == POOL_SLOT_BYTES || (a - b) == POOL_SLOT_BYTES);
    pool_destroy(&p);
}

static void test_alloc_pair_then_lifo_free_restores_total(void)
{
    pool_t p;
    void* a; void* b;
    int total;
    pool_init(&p);
    a = alloc_hot(&p);
    b = alloc_hot(&p);
    free_hot(&p, b);
    free_hot(&p, a);
    total = pool_total_free_slots(&p.tier[POOL_TIER_HOT]);
    ASSERT_EQ_INT(total, POOL_TIER_SLOTS_HOT);
    pool_destroy(&p);
}

static void test_alloc_pair_then_fifo_free_restores_total(void)
{
    pool_t p;
    void* a; void* b;
    int total;
    pool_init(&p);
    a = alloc_hot(&p);
    b = alloc_hot(&p);
    free_hot(&p, a);
    free_hot(&p, b);
    total = pool_total_free_slots(&p.tier[POOL_TIER_HOT]);
    ASSERT_EQ_INT(total, POOL_TIER_SLOTS_HOT);
    pool_destroy(&p);
}

static void test_alloc_warm_distinct_from_hot(void)
{
    pool_t p;
    void* h; void* w;
    pool_init(&p);
    h = alloc_hot(&p);
    w = pool_alloc(&p, POOL_TIER_WARM, 0);
    ASSERT_TRUE(h != w);
    pool_destroy(&p);
}

static void test_alloc_cold_distinct_from_hot(void)
{
    pool_t p;
    void* h; void* c;
    pool_init(&p);
    h = alloc_hot(&p);
    c = pool_alloc(&p, POOL_TIER_COLD, 0);
    ASSERT_TRUE(h != c);
    pool_destroy(&p);
}

static void test_alloc_warm_distinct_from_cold(void)
{
    pool_t p;
    void* w; void* c;
    pool_init(&p);
    w = pool_alloc(&p, POOL_TIER_WARM, 0);
    c = pool_alloc(&p, POOL_TIER_COLD, 0);
    ASSERT_TRUE(w != c);
    pool_destroy(&p);
}

static void test_total_free_initial_hot_is_256(void)
{
    pool_t p;
    pool_init(&p);
    ASSERT_EQ_INT(pool_total_free_slots(&p.tier[POOL_TIER_HOT]),
                  POOL_TIER_SLOTS_HOT);
    pool_destroy(&p);
}

static void test_total_free_initial_warm_is_64(void)
{
    pool_t p;
    pool_init(&p);
    ASSERT_EQ_INT(pool_total_free_slots(&p.tier[POOL_TIER_WARM]),
                  POOL_TIER_SLOTS_WARM);
    pool_destroy(&p);
}

static void test_total_free_initial_cold_is_64(void)
{
    pool_t p;
    pool_init(&p);
    ASSERT_EQ_INT(pool_total_free_slots(&p.tier[POOL_TIER_COLD]),
                  POOL_TIER_SLOTS_COLD);
    pool_destroy(&p);
}

static void test_buddy_intra_hot_zero(void)
{
    pool_t p;
    pool_init(&p);
    ASSERT_EQ_INT(buddy_intra(&p.tier[POOL_TIER_HOT], POOL_TIER_BASE_HOT), 0);
    pool_destroy(&p);
}

static void test_buddy_intra_cold_zero(void)
{
    pool_t p;
    pool_init(&p);
    ASSERT_EQ_INT(buddy_intra(&p.tier[POOL_TIER_COLD], POOL_TIER_BASE_COLD), 0);
    pool_destroy(&p);
}

static void test_buddy_sibling_level_zero_at_zero(void)
{
    pool_t p;
    pool_init(&p);
    ASSERT_EQ_INT(buddy_sibling(&p.tier[POOL_TIER_HOT], POOL_TIER_BASE_HOT, 0),
                  POOL_TIER_BASE_HOT + 1);
    pool_destroy(&p);
}

static void test_buddy_sibling_level_one_at_zero(void)
{
    pool_t p;
    pool_init(&p);
    ASSERT_EQ_INT(buddy_sibling(&p.tier[POOL_TIER_HOT], POOL_TIER_BASE_HOT, 1),
                  POOL_TIER_BASE_HOT + 2);
    pool_destroy(&p);
}

static void test_buddy_level_size_powers(void)
{
    ASSERT_EQ_INT(buddy_level_size(0), 1);
    ASSERT_EQ_INT(buddy_level_size(3), 8);
    ASSERT_EQ_INT(buddy_level_size(7), 128);
}

int main(void)
{
    RUN_CASE(test_pool_init_returns_zero);
    RUN_CASE(test_pool_init_then_destroy_no_crash);
    RUN_CASE(test_alloc_hot_returns_non_null);
    RUN_CASE(test_alloc_warm_returns_non_null);
    RUN_CASE(test_alloc_cold_returns_non_null);
    RUN_CASE(test_alloc_hot_writeable);
    RUN_CASE(test_alloc_hot_pointer_in_hot_arena);
    RUN_CASE(test_two_hot_allocs_distinct);
    RUN_CASE(test_alloc_pair_no_overlap);
    RUN_CASE(test_alloc_pair_then_lifo_free_restores_total);
    RUN_CASE(test_alloc_pair_then_fifo_free_restores_total);
    RUN_CASE(test_alloc_warm_distinct_from_hot);
    RUN_CASE(test_alloc_cold_distinct_from_hot);
    RUN_CASE(test_alloc_warm_distinct_from_cold);
    RUN_CASE(test_total_free_initial_hot_is_256);
    RUN_CASE(test_total_free_initial_warm_is_64);
    RUN_CASE(test_total_free_initial_cold_is_64);
    RUN_CASE(test_buddy_intra_hot_zero);
    RUN_CASE(test_buddy_intra_cold_zero);
    RUN_CASE(test_buddy_sibling_level_zero_at_zero);
    RUN_CASE(test_buddy_sibling_level_one_at_zero);
    RUN_CASE(test_buddy_level_size_powers);

    fprintf(stderr, "ran=%d failed=%d\n", g_tests_run, g_tests_failed);
    return g_tests_failed == 0 ? 0 : 1;
}
