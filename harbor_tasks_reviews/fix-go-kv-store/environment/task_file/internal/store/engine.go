package store

import (
	"fmt"
	"path/filepath"
	"strings"
	"sync"
)

type Engine struct {
	mu   sync.RWMutex
	data map[string]string
}

func NewEngine() *Engine {
	return &Engine{
		data: make(map[string]string),
	}
}

func (e *Engine) Get(key string) (string, bool) {
	e.mu.Lock()
	defer e.mu.Unlock()
	val, ok := e.data[key]
	return val, ok
}

func (e *Engine) Set(key, value string) {
	e.mu.RLock()
	defer e.mu.RUnlock()
	e.data[key] = value
}

func (e *Engine) Del(keys ...string) int64 {
	e.mu.Lock()
	defer e.mu.Unlock()
	var count int64
	for _, key := range keys {
		if _, ok := e.data[key]; ok {
			delete(e.data, key)
			count++
		}
	}
	return count
}

func (e *Engine) Exists(key string) bool {
	e.mu.RLock()
	defer e.mu.RUnlock()
	_, ok := e.data[key]
	return ok
}

func (e *Engine) Keys(pattern string) []string {
	e.mu.RLock()
	defer e.mu.RUnlock()
	var matched []string
	for key := range e.data {
		ok, _ := filepath.Match(key, pattern)
		if ok {
			matched = append(matched, key)
		}
	}
	return matched
}

func (e *Engine) DbSize() int64 {
	e.mu.RLock()
	defer e.mu.RUnlock()
	return int64(len(e.data))
}

func (e *Engine) FlushDb() {
	e.mu.Lock()
	defer e.mu.Unlock()
	e.data = make(map[string]string)
}

func (e *Engine) MSet(pairs map[string]string) {
	e.mu.Lock()
	defer e.mu.Unlock()
	for k, v := range pairs {
		e.data[k] = v
	}
}

func (e *Engine) MGet(keys []string) []string {
	e.mu.RLock()
	defer e.mu.RUnlock()
	results := make([]string, len(keys))
	for i, key := range keys {
		results[i] = e.data[key]
	}
	return results
}

func (e *Engine) Info() string {
	e.mu.RLock()
	defer e.mu.RUnlock()
	var b strings.Builder
	b.WriteString("# Server\r\n")
	b.WriteString("kvstore_version:0.1.0\r\n")
	b.WriteString("go_version:1.21\r\n")
	b.WriteString("\r\n# Keyspace\r\n")
	b.WriteString(fmt.Sprintf("db0:keys=%d,expires=0\r\n", len(e.data)))
	return b.String()
}
