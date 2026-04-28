package store

import (
	"sync"
	"time"
)

type ExpiryManager struct {
	mu       sync.Mutex
	expiries map[string]time.Time
	engine   *Engine
	stopCh   chan struct{}
}

func NewExpiryManager(engine *Engine) *ExpiryManager {
	return &ExpiryManager{
		expiries: make(map[string]time.Time),
		engine:   engine,
		stopCh:   make(chan struct{}),
	}
}

func (m *ExpiryManager) SetExpiry(key string, ttl time.Duration) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.expiries[key] = time.Now().Add(ttl)
}

func (m *ExpiryManager) GetTTL(key string) int64 {
	m.mu.Lock()
	defer m.mu.Unlock()
	exp, ok := m.expiries[key]
	if !ok {
		return -1
	}
	remaining := time.Until(exp)
	if remaining <= 0 {
		return -2
	}
	return int64(remaining.Seconds())
}

func (m *ExpiryManager) RemoveExpiry(key string) {
	m.mu.Lock()
	defer m.mu.Unlock()
	delete(m.expiries, key)
}

func (m *ExpiryManager) IsExpired(key string) bool {
	m.mu.Lock()
	defer m.mu.Unlock()
	exp, ok := m.expiries[key]
	if !ok {
		return false
	}
	return time.Now().After(exp)
}

func (m *ExpiryManager) Start(intervalMs int) {
	if intervalMs <= 0 {
		intervalMs = 500
	}
	ticker := time.NewTicker(time.Duration(intervalMs) * time.Millisecond)
	go func() {
		defer ticker.Stop()
		for {
			select {
			case <-ticker.C:
				m.cleanup()
			case <-m.stopCh:
				return
			}
		}
	}()
}

func (m *ExpiryManager) Stop() {
	close(m.stopCh)
}

func (m *ExpiryManager) cleanup() {
	m.mu.Lock()
	defer m.mu.Unlock()
	now := time.Now()
	for key, expireAt := range m.expiries {
		if now.Before(expireAt) {
			m.engine.Del(key)
			delete(m.expiries, key)
		}
	}
}
