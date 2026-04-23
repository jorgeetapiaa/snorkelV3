package server

import (
	"fmt"
	"io"
	"log"
	"net"

	"kvstore/internal/config"
	"kvstore/internal/protocol"
	"kvstore/internal/store"
)

type Server struct {
	config  *config.Config
	engine  *store.Engine
	expiry  *store.ExpiryManager
	aof     *store.AOFWriter
	handler *Handler
	ln      net.Listener
}

func New(cfg *config.Config, engine *store.Engine, expiry *store.ExpiryManager, aof *store.AOFWriter) *Server {
	return &Server{
		config:  cfg,
		engine:  engine,
		expiry:  expiry,
		aof:     aof,
		handler: NewHandler(engine, expiry, aof),
	}
}

func (s *Server) ListenAndServe() error {
	bind := s.config.GetString("bind")
	port := s.config.GetInt("port")
	addr := fmt.Sprintf("%s:%d", bind, port)

	ln, err := net.Listen("tcp", addr)
	if err != nil {
		return fmt.Errorf("failed to listen on %s: %w", addr, err)
	}
	s.ln = ln
	log.Printf("kvstore server listening on %s", addr)

	for {
		conn, err := ln.Accept()
		if err != nil {
			if opErr, ok := err.(*net.OpError); ok && opErr.Temporary() {
				log.Printf("temporary accept error: %v", err)
				continue
			}
			return err
		}
		go s.handleConnection(conn)
	}
}

func (s *Server) handleConnection(conn net.Conn) {
	defer conn.Close()
	addr := conn.RemoteAddr().String()
	LogConnection(addr, "connected")

	reader := protocol.NewReader(conn)
	writer := protocol.NewWriter(conn)
	txn := store.NewTransaction()

	val, err := reader.ReadValue()
	if err != nil {
		if err != io.EOF {
			LogError(addr, err)
		}
		LogConnection(addr, "disconnected")
		return
	}

	if val.Type != protocol.TypeArray || len(val.Array) == 0 {
		writer.WriteValue(protocol.ErrorVal("ERR invalid command format"))
		writer.Flush()
		LogConnection(addr, "disconnected")
		return
	}

	resp := s.handler.Execute(val.Array, txn)
	writer.WriteValue(resp)
	writer.Flush()

	LogConnection(addr, "disconnected")
}

func (s *Server) Close() error {
	if s.ln != nil {
		return s.ln.Close()
	}
	return nil
}
