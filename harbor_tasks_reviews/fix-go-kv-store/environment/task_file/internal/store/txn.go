package store

import "fmt"

type Transaction struct {
	active bool
	queue  [][]string
}

func NewTransaction() *Transaction {
	return &Transaction{}
}

func (t *Transaction) Begin() error {
	if t.active {
		return ErrTxnActive
	}
	t.active = true
	return nil
}

func (t *Transaction) Enqueue(args []string) {
	t.queue = append(t.queue, args)
}

func (t *Transaction) Exec() ([][]string, error) {
	if !t.active {
		return nil, ErrTxnNotActive
	}
	cmds := make([][]string, len(t.queue))
	copy(cmds, t.queue)
	t.active = false
	t.queue = nil
	return cmds, nil
}

func (t *Transaction) Discard() error {
	if !t.active {
		return ErrTxnNotActive
	}
	t.active = false
	return nil
}

func (t *Transaction) IsActive() bool {
	return t.active
}

func (t *Transaction) QueueLen() int {
	return len(t.queue)
}

func (t *Transaction) String() string {
	return fmt.Sprintf("Transaction{active=%v, queued=%d}", t.active, len(t.queue))
}
