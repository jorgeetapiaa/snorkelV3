#ifndef TB_SEGMENT_HDR
#define TB_SEGMENT_HDR

#include <stdint.h>

typedef struct tb_ctx {
  uint64_t gen;
  uint64_t epoch;
  int staged;
  int durable_closed;
  int hook_done;
  int publish_early;
} tb_ctx;

#include "seg_proto_reset.h"
#include "seg_proto_new.h"
#include "seg_proto_free.h"
#include "seg_proto_fn_q7.h"
#include "seg_proto_route.h"
#include "seg_proto_crash.h"
#include "seg_proto_replay_fence.h"

#endif
