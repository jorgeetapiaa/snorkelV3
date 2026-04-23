package server

import (
	"log"
	"net"
	"time"
)

type ConnWrapper struct {
	net.Conn
	created time.Time
}

func NewConnWrapper(c net.Conn) *ConnWrapper {
	return &ConnWrapper{
		Conn:    c,
		created: time.Now(),
	}
}

func LogConnection(addr string, action string) {
	log.Printf("[conn] %s %s", action, addr)
}

func LogCommand(addr string, cmd string, args int) {
	log.Printf("[cmd] %s %s (%d args)", addr, cmd, args)
}

func LogError(addr string, err error) {
	if err != nil {
		log.Printf("[error] %s %v", addr, err)
	}
}
