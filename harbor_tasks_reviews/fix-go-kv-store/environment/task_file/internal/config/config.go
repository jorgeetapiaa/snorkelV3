package config

import (
	"bufio"
	"fmt"
	"os"
	"strconv"
	"strings"
)

type Config struct {
	values   map[string]string
	defaults map[string]string
}

func New() *Config {
	return &Config{
		values: make(map[string]string),
		defaults: map[string]string{
			"port":             "6379",
			"bind":             "127.0.0.1",
			"max_clients":      "64",
			"max_memory":       "0",
			"aof_enabled":      "false",
			"aof_path":         "/app/data/appendonly.aof",
			"aof_fsync":        "everysec",
			"expiry_check_ms":  "500",
			"log_level":        "info",
			"log_file":         "/app/logs/kvstore.log",
		},
	}
}

func Load(path string) (*Config, error) {
	c := New()

	f, err := os.Open(path)
	if err != nil {
		return nil, fmt.Errorf("config: cannot open %s: %w", path, err)
	}
	defer f.Close()

	scanner := bufio.NewScanner(f)
	lineNum := 0
	for scanner.Scan() {
		lineNum++
		line := strings.TrimSpace(scanner.Text())
		if line == "" || line[0] == '#' {
			continue
		}
		parts := strings.SplitN(line, "=", 2)
		if len(parts) != 2 {
			continue
		}
		key := strings.TrimSpace(parts[0])
		value := strings.TrimSpace(parts[1])
		c.values[key] = value
	}
	return c, scanner.Err()
}

func (c *Config) GetString(key string) string {
	if v, ok := c.values[key]; ok {
		return v
	}
	if v, ok := c.defaults[key]; ok {
		return v
	}
	return ""
}

func (c *Config) GetInt(key string) int {
	raw := c.GetString(key)
	n, err := strconv.Atoi(raw)
	if err != nil {
		def, ok := c.defaults[key]
		if !ok {
			return 0
		}
		n, _ = strconv.Atoi(def)
		return n
	}
	return n
}

func (c *Config) GetBool(key string) bool {
	raw := strings.ToLower(c.GetString(key))
	return raw == "true" || raw == "1" || raw == "yes"
}

func (c *Config) String() string {
	var b strings.Builder
	for k, v := range c.values {
		b.WriteString(fmt.Sprintf("  %s = %s\n", k, v))
	}
	return b.String()
}
