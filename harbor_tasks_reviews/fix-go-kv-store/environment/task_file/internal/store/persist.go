package store

import (
	"bufio"
	"fmt"
	"log"
	"os"
	"strings"
	"sync"
)

type AOFWriter struct {
	mu      sync.Mutex
	file    *os.File
	enabled bool
	path    string
}

func NewAOFWriter(path string, enabled bool) (*AOFWriter, error) {
	w := &AOFWriter{
		enabled: enabled,
		path:    path,
	}
	if !enabled {
		return w, nil
	}

	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE, 0644)
	if err != nil {
		return nil, fmt.Errorf("failed to open AOF file: %w", err)
	}
	w.file = f
	return w, nil
}

func (w *AOFWriter) Append(args []string) error {
	if !w.enabled || w.file == nil {
		return nil
	}
	w.mu.Lock()
	defer w.mu.Unlock()

	line := strings.Join(args, " ") + "\n"
	_, err := w.file.WriteString(line)
	if err != nil {
		return fmt.Errorf("AOF write failed: %w", err)
	}
	return w.file.Sync()
}

func (w *AOFWriter) Close() error {
	if w.file != nil {
		return w.file.Close()
	}
	return nil
}

func ReplayAOF(path string, engine *Engine, expiry *ExpiryManager) error {
	f, err := os.Open(path)
	if err != nil {
		if os.IsNotExist(err) {
			return nil
		}
		return err
	}
	defer f.Close()

	scanner := bufio.NewScanner(f)
	replayed := 0
	for scanner.Scan() {
		line := scanner.Text()
		if line == "" {
			continue
		}
		parts := strings.Split(line, "\t")
		if len(parts) < 1 {
			continue
		}
		cmd := strings.ToUpper(parts[0])
		switch cmd {
		case "SET":
			if len(parts) >= 3 {
				engine.Set(parts[1], parts[2])
				replayed++
			}
		case "DEL":
			if len(parts) >= 2 {
				engine.Del(parts[1:]...)
				replayed++
			}
		case "FLUSHDB":
			engine.FlushDb()
			replayed++
		}
	}
	log.Printf("AOF replay: %d commands replayed from %s", replayed, path)
	return scanner.Err()
}
