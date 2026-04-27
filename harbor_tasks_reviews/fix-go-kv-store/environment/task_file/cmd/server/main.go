package main

import (
	"flag"
	"log"
	"os"
	"os/signal"
	"syscall"

	"kvstore/internal/config"
	"kvstore/internal/server"
	"kvstore/internal/store"
)

func main() {
	configPath := flag.String("config", "/app/conf/kvstore.conf", "path to config file")
	flag.Parse()

	cfg, err := config.Load(*configPath)
	if err != nil {
		log.Fatalf("failed to load config: %v", err)
	}
	log.Printf("config loaded from %s", *configPath)

	os.MkdirAll("/app/data", 0755)
	os.MkdirAll("/app/logs", 0755)

	engine := store.NewEngine()
	expiry := store.NewExpiryManager(engine)
	aof, err := store.NewAOFWriter(
		cfg.GetString("aof_path"),
		cfg.GetBool("aof_enabled"),
	)
	if err != nil {
		log.Fatalf("failed to initialize AOF: %v", err)
	}

	if cfg.GetBool("aof_enabled") {
		err = store.ReplayAOF(cfg.GetString("aof_path"), engine, expiry)
		if err != nil {
			log.Printf("warning: AOF replay error: %v", err)
		}
	}

	expiryInterval := cfg.GetInt("expiry_check_ms")
	expiry.Start(expiryInterval)
	log.Printf("expiry checker started (interval=%dms)", expiryInterval)

	srv := server.New(cfg, engine, expiry, aof)

	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, syscall.SIGINT, syscall.SIGTERM)
	go func() {
		sig := <-sigCh
		log.Printf("received signal %v, shutting down...", sig)
		srv.Close()
		aof.Close()
		expiry.Stop()
		os.Exit(0)
	}()

	log.Fatal(srv.ListenAndServe())
}
