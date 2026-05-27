package replay

/*
#cgo CFLAGS: -I${SRCDIR}/../../src/segment
#cgo LDFLAGS: ${SRCDIR}/../../libsegment.a
#include "header.h"
*/
import "C"

// FenceCommit publishes replay fence state for the given epoch.
func FenceCommit(epoch uint64) int {
	return int(C.replay_fence_commit(C.uint64_t(epoch)))
}

// FenceMarked reports whether the native fence recorded the epoch.
func FenceMarked(epoch uint64) bool {
	return C.replay_fence_marked(C.uint64_t(epoch)) != 0
}
