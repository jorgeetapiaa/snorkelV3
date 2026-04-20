package tuilib

import "os"

func GetAPIBaseURL() string {
	if v := os.Getenv("API_BASE_URL"); v != "" {
		return v
	}
	return "http://127.0.0.1:5000"
}
