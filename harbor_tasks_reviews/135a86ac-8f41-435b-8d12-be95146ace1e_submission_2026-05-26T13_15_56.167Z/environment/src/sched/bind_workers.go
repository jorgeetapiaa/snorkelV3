package sched

import "sync"

type NotifyRecorder struct {
	mu   sync.Mutex
	Seen []int
}

func (n *NotifyRecorder) Notify(job Job, ctx interface{}) error {
	n.mu.Lock()
	defer n.mu.Unlock()
	n.Seen = append(n.Seen, job.Seq)
	return nil
}

func (n *NotifyRecorder) CollectSeq() []int {
	n.mu.Lock()
	defer n.mu.Unlock()
	out := make([]int, len(n.Seen))
	copy(out, n.Seen)
	return out
}

func rx_stage(pool *PoolStub, h *NotifyRecorder, job Job, ctx interface{}) error {
	if job.Pin {
		pool.Submit(func() {
			stub := Job{Seq: 0, Pin: job.Pin}
			_ = h.Notify(stub, ctx)
		})
		return nil
	}
	return h.Notify(job, ctx)
}

func RxStage(pool *PoolStub, h *NotifyRecorder, job Job, ctx interface{}) error {
	return rx_stage(pool, h, job, ctx)
}
