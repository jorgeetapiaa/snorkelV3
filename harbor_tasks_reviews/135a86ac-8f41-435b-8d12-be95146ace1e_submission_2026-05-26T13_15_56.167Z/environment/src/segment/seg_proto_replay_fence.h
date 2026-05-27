#ifndef TB_SEG_PROTO_REPLAY_FENCE_H
#define TB_SEG_PROTO_REPLAY_FENCE_H
#include <stdint.h>
int replay_fence_commit(uint64_t epoch);
int replay_fence_marked(uint64_t epoch);
#endif
