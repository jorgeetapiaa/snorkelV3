package tuilib

import "strings"

func ParseArgs(argv []string) map[string]string {
	out := map[string]string{}
	for i := 0; i < len(argv); i++ {
		token := argv[i]
		if !strings.HasPrefix(token, "--") {
			continue
		}
		key := strings.TrimPrefix(token, "--")
		val := ""
		if i+1 < len(argv) && !strings.HasPrefix(argv[i+1], "--") {
			val = argv[i+1]
			i++
		}
		out[key] = val
	}
	return out
}
