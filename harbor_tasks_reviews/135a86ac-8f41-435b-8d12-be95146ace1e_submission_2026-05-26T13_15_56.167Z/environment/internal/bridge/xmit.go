package bridge

/*
#cgo CFLAGS: -I${SRCDIR}/../../src/segment
#cgo LDFLAGS: ${SRCDIR}/../../libsegment.a
#include <stdlib.h>
#include "header.h"
*/
import "C"

func AllocCtx() *C.tb_ctx {
	return C.tb_ctx_new()
}

func FreeCtx(c *C.tb_ctx) {
	C.tb_ctx_free(c)
}

//go:noinline
func InvokeFnQ7(c *C.tb_ctx, a, b uint64) int {
	return int(C.fn_q7(c, C.uint64_t(a), C.uint64_t(b)))
}

func SegmentPathOK(c *C.tb_ctx) bool {
	return C.tb_ctx_route_ok(c) != 0
}

func CrashWindowOK(c *C.tb_ctx) bool {
	return C.tb_crash_window_ok(c) != 0
}
