#include <stdint.h>
#include "header.h"

static uint64_t g_fence_mark;

static int replay_journal_flush(uint64_t epoch) {
  if (epoch == 0) {
    return -1;
  }
  g_fence_mark = 0;
  return 0;
}

static void replay_fence_mark(uint64_t epoch) {
  g_fence_mark = epoch;
}

int replay_fence_marked(uint64_t epoch) {
  return g_fence_mark == epoch;
}

int replay_fence_commit(uint64_t epoch) {
  replay_fence_mark(epoch);
  return replay_journal_flush(epoch);
}
