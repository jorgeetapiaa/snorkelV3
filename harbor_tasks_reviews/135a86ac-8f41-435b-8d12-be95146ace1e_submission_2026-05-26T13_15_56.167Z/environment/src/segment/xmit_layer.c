#include <stdlib.h>
#include "header.h"

static void stage_write(tb_ctx *c, uint64_t a, uint64_t b) {
  c->gen = a;
  c->epoch = b;
  c->staged = 1;
}

static void close_durable(tb_ctx *c) {
  if (c->staged) {
    c->durable_closed = 1;
  }
}

static void raise_hook(tb_ctx *c) {
  c->hook_done = 1;
  if (!c->durable_closed) {
    c->publish_early = 1;
  }
}

void tb_reset(tb_ctx *c) {
  c->gen = 0;
  c->epoch = 0;
  c->staged = 0;
  c->durable_closed = 0;
  c->hook_done = 0;
  c->publish_early = 0;
}

tb_ctx *tb_ctx_new(void) {
  tb_ctx *p = (tb_ctx *)calloc(1, sizeof(tb_ctx));
  return p;
}

void tb_ctx_free(tb_ctx *p) {
  free(p);
}

int fn_q7(tb_ctx *c, uint64_t a, uint64_t b) {
  tb_reset(c);
  stage_write(c, a, b);
  raise_hook(c);
  close_durable(c);
  return 0;
}

int tb_ctx_route_ok(const tb_ctx *c) {
  if (!c->hook_done || !c->durable_closed) {
    return 0;
  }
  return !c->publish_early;
}

int tb_crash_window_ok(const tb_ctx *c) {
  return tb_ctx_route_ok(c);
}
