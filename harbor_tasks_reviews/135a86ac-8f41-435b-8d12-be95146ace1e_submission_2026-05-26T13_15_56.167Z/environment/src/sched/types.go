package sched

type Handler interface {
	Notify(job Job, ctx interface{}) error
}

type Job struct {
	Seq int
	Pin bool
}

type PoolStub struct {
	queue []func()
}

func NewPoolStub() *PoolStub {
	return &PoolStub{}
}

func (p *PoolStub) Drain() {
	for _, fn := range p.queue {
		fn()
	}
	p.queue = nil
}

func (p *PoolStub) Submit(fn func()) {
	p.queue = append(p.queue, fn)
}
