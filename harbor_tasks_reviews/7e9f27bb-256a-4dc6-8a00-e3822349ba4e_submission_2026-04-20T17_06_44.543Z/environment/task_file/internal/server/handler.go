package server

import (
	"strconv"
	"strings"
	"time"

	"kvstore/internal/protocol"
	"kvstore/internal/store"
)

type Handler struct {
	engine *store.Engine
	expiry *store.ExpiryManager
	aof    *store.AOFWriter
}

func NewHandler(engine *store.Engine, expiry *store.ExpiryManager, aof *store.AOFWriter) *Handler {
	return &Handler{
		engine: engine,
		expiry: expiry,
		aof:    aof,
	}
}

func (h *Handler) Execute(args []protocol.Value, txn *store.Transaction) protocol.Value {
	if len(args) == 0 {
		return protocol.ErrorVal(protocol.ErrWrongArgs)
	}
	cmd := strings.ToUpper(args[0].Str)

	if txn.IsActive() && cmd != protocol.CmdExec && cmd != protocol.CmdDiscard {
		strs := make([]string, len(args))
		for i, a := range args {
			strs[i] = a.Str
		}
		txn.Enqueue(strs)
		return protocol.SimpleString("QUEUED")
	}

	switch cmd {
	case protocol.CmdPing:
		return h.handlePing(args)
	case protocol.CmdSet:
		return h.handleSet(args)
	case protocol.CmdGet:
		return h.handleGet(args)
	case protocol.CmdDel:
		return h.handleDel(args)
	case protocol.CmdExists:
		return h.handleExists(args)
	case protocol.CmdExpire:
		return h.handleExpire(args)
	case protocol.CmdTTL:
		return h.handleTTL(args)
	case protocol.CmdKeys:
		return h.handleKeys(args)
	case protocol.CmdDbsize:
		return h.handleDbsize()
	case protocol.CmdFlushdb:
		return h.handleFlushdb()
	case protocol.CmdMulti:
		return h.handleMulti(txn)
	case protocol.CmdExec:
		return h.handleExec(txn)
	case protocol.CmdDiscard:
		return h.handleDiscard(txn)
	case protocol.CmdInfo:
		return h.handleInfo()
	case protocol.CmdMset:
		return h.handleMSet(args)
	case protocol.CmdMget:
		return h.handleMGet(args)
	default:
		return protocol.ErrorVal(protocol.ErrUnknownCmd + " '" + cmd + "'")
	}
}

func (h *Handler) handlePing(args []protocol.Value) protocol.Value {
	if len(args) > 1 {
		return protocol.BulkString(args[1].Str)
	}
	return protocol.SimpleString("PONG")
}

func (h *Handler) handleSet(args []protocol.Value) protocol.Value {
	if len(args) < 3 {
		return protocol.ErrorVal(protocol.ErrWrongArgs + " for 'SET' command")
	}
	key := args[1].Str
	value := args[2].Str

	h.engine.Set(key, value)
	h.aof.Append([]string{"SET", key, value})

	// Handle EX option for TTL
	if len(args) >= 5 {
		opt := strings.ToUpper(args[3].Str)
		if opt == "EX" {
			seconds, err := strconv.Atoi(args[4].Str)
			if err != nil {
				return protocol.ErrorVal(protocol.ErrNotAnInteger)
			}
			h.expiry.SetExpiry(key, time.Duration(seconds))
		} else if opt == "PX" {
			ms, err := strconv.Atoi(args[4].Str)
			if err != nil {
				return protocol.ErrorVal(protocol.ErrNotAnInteger)
			}
			h.expiry.SetExpiry(key, time.Duration(ms)*time.Millisecond)
		}
	}

	return protocol.SimpleString("OK")
}

func (h *Handler) handleGet(args []protocol.Value) protocol.Value {
	if len(args) != 2 {
		return protocol.ErrorVal(protocol.ErrWrongArgs + " for 'GET' command")
	}
	key := args[1].Str

	if h.expiry.IsExpired(key) {
		h.engine.Del(key)
		h.expiry.RemoveExpiry(key)
		return protocol.NullBulk()
	}

	val, ok := h.engine.Get(key)
	if !ok {
		return protocol.NullBulk()
	}
	return protocol.BulkString(val)
}

func (h *Handler) handleDel(args []protocol.Value) protocol.Value {
	if len(args) < 2 {
		return protocol.ErrorVal(protocol.ErrWrongArgs + " for 'DEL' command")
	}
	keys := make([]string, len(args)-1)
	for i := 1; i < len(args); i++ {
		keys[i-1] = args[i].Str
		h.expiry.RemoveExpiry(args[i].Str)
	}
	count := h.engine.Del(keys...)
	h.aof.Append(append([]string{"DEL"}, keys...))
	return protocol.IntegerVal(count)
}

func (h *Handler) handleExists(args []protocol.Value) protocol.Value {
	if len(args) != 2 {
		return protocol.ErrorVal(protocol.ErrWrongArgs + " for 'EXISTS' command")
	}
	if h.engine.Exists(args[1].Str) {
		return protocol.IntegerVal(1)
	}
	return protocol.IntegerVal(0)
}

func (h *Handler) handleExpire(args []protocol.Value) protocol.Value {
	if len(args) != 3 {
		return protocol.ErrorVal(protocol.ErrWrongArgs + " for 'EXPIRE' command")
	}
	if !h.engine.Exists(args[1].Str) {
		return protocol.IntegerVal(0)
	}
	seconds, err := strconv.Atoi(args[2].Str)
	if err != nil {
		return protocol.ErrorVal(protocol.ErrNotAnInteger)
	}
	h.expiry.SetExpiry(args[1].Str, time.Duration(seconds)*time.Second)
	return protocol.IntegerVal(1)
}

func (h *Handler) handleTTL(args []protocol.Value) protocol.Value {
	if len(args) != 2 {
		return protocol.ErrorVal(protocol.ErrWrongArgs + " for 'TTL' command")
	}
	if !h.engine.Exists(args[1].Str) {
		return protocol.IntegerVal(-2)
	}
	ttl := h.expiry.GetTTL(args[1].Str)
	return protocol.IntegerVal(ttl)
}

func (h *Handler) handleKeys(args []protocol.Value) protocol.Value {
	pattern := "*"
	if len(args) >= 2 {
		pattern = args[1].Str
	}
	keys := h.engine.Keys(pattern)
	elems := make([]protocol.Value, len(keys))
	for i, k := range keys {
		elems[i] = protocol.BulkString(k)
	}
	return protocol.ArrayVal(elems)
}

func (h *Handler) handleDbsize() protocol.Value {
	return protocol.IntegerVal(h.engine.DbSize())
}

func (h *Handler) handleFlushdb() protocol.Value {
	h.engine.FlushDb()
	h.aof.Append([]string{"FLUSHDB"})
	return protocol.SimpleString("OK")
}

func (h *Handler) handleMulti(txn *store.Transaction) protocol.Value {
	err := txn.Begin()
	if err != nil {
		return protocol.ErrorVal(err.Error())
	}
	return protocol.SimpleString("OK")
}

func (h *Handler) handleExec(txn *store.Transaction) protocol.Value {
	cmds, err := txn.Exec()
	if err != nil {
		return protocol.ErrorVal(protocol.ErrNotInMulti)
	}
	results := make([]protocol.Value, len(cmds))
	for i, cmdArgs := range cmds {
		args := make([]protocol.Value, len(cmdArgs))
		for j, s := range cmdArgs {
			args[j] = protocol.BulkString(s)
		}
		results[i] = h.Execute(args, txn)
	}
	return protocol.ArrayVal(results)
}

func (h *Handler) handleDiscard(txn *store.Transaction) protocol.Value {
	err := txn.Discard()
	if err != nil {
		return protocol.ErrorVal(err.Error())
	}
	return protocol.SimpleString("OK")
}

func (h *Handler) handleInfo() protocol.Value {
	return protocol.BulkString(h.engine.Info())
}

func (h *Handler) handleMSet(args []protocol.Value) protocol.Value {
	if len(args) < 3 || (len(args)-1)%2 != 0 {
		return protocol.ErrorVal(protocol.ErrWrongArgs + " for 'MSET' command")
	}
	pairs := make(map[string]string)
	for i := 1; i < len(args); i += 2 {
		pairs[args[i].Str] = args[i+1].Str
	}
	h.engine.MSet(pairs)
	for k, v := range pairs {
		h.aof.Append([]string{"SET", k, v})
	}
	return protocol.SimpleString("OK")
}

func (h *Handler) handleMGet(args []protocol.Value) protocol.Value {
	if len(args) < 2 {
		return protocol.ErrorVal(protocol.ErrWrongArgs + " for 'MGET' command")
	}
	keys := make([]string, len(args)-1)
	for i := 1; i < len(args); i++ {
		keys[i-1] = args[i].Str
	}
	vals := h.engine.MGet(keys)
	elems := make([]protocol.Value, len(vals))
	for i, v := range vals {
		if v == "" && !h.engine.Exists(keys[i]) {
			elems[i] = protocol.NullBulk()
		} else {
			elems[i] = protocol.BulkString(v)
		}
	}
	return protocol.ArrayVal(elems)
}
