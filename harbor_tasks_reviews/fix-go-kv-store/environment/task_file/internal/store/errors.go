package store

import "errors"

var (
	ErrKeyNotFound  = errors.New("key not found")
	ErrKeyExpired   = errors.New("key expired")
	ErrInvalidType  = errors.New("invalid type for operation")
	ErrAOFDisabled  = errors.New("AOF persistence is disabled")
	ErrAOFCorrupted = errors.New("AOF file is corrupted")
	ErrTxnNotActive = errors.New("no transaction in progress")
	ErrTxnActive    = errors.New("transaction already in progress")
)
