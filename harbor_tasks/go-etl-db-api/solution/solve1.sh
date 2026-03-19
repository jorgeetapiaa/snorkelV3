#!/usr/bin/env bash
# Oracle solution for milestone 1: Set Up API Connection.
# The full solution satisfies all three milestones.

set -euo pipefail

cat > /app/main.go <<'GOEOF'
package main

import (
	"encoding/csv"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"time"
)

const (
	defaultAPIBaseURL = "http://127.0.0.1:5000"
	outputDir        = "/app/output"
	outputCSV        = "/app/output/user_activity.csv"
	maxRetries       = 3
	baseBackoffMs    = 200
)

var retryableStatus = map[int]bool{
	429: true, 500: true, 502: true, 503: true, 504: true,
}

type userAccumulator struct {
	userID        string
	userName      string
	active        bool
	activityTypes []string
}

type csvRow struct {
	userID        string
	userName      string
	loginCount    int
	pageViewCount int
	downloadCount int
	logoutCount   int
	total         int
}

func trimTrailingSlash(s string) string {
	for strings.HasSuffix(s, "/") {
		s = strings.TrimSuffix(s, "/")
	}
	return s
}

func isWellFormedUser(m map[string]any) bool {
	id, ok := m["id"].(string)
	if !ok || strings.TrimSpace(id) == "" {
		return false
	}
	activities, ok := m["activities"]
	if !ok || activities == nil {
		return false
	}
	if _, ok := activities.([]any); !ok {
		return false
	}
	activeVal, ok := m["active"]
	if !ok {
		return false
	}
	if _, ok := activeVal.(bool); !ok {
		return false
	}
	return true
}

func getString(m map[string]any, key, fallback string) string {
	v, ok := m[key]
	if !ok || v == nil {
		return fallback
	}
	s, ok := v.(string)
	if !ok {
		return fallback
	}
	return s
}

func getInt(m map[string]any, key string, fallback int) int {
	v, ok := m[key]
	if !ok || v == nil {
		return fallback
	}
	switch n := v.(type) {
	case float64:
		return int(n)
	case int:
		return n
	}
	return fallback
}

func getBool(m map[string]any, key string, fallback bool) bool {
	v, ok := m[key]
	if !ok || v == nil {
		return fallback
	}
	b, ok := v.(bool)
	if !ok {
		return fallback
	}
	return b
}

func fetchPage(apiBaseURL string, page int) (map[string]any, error) {
	client := &http.Client{Timeout: 5 * time.Second}
	reqURL := fmt.Sprintf("%s/api/activities?page=%d", apiBaseURL, page)

	for attempt := 1; attempt <= maxRetries+1; attempt++ {
		resp, err := client.Get(reqURL)
		if err != nil {
			if attempt <= maxRetries {
				time.Sleep(time.Duration(baseBackoffMs*attempt) * time.Millisecond)
				continue
			}
			return nil, fmt.Errorf("unable to fetch page %d after retries: %w", page, err)
		}

		body, _ := io.ReadAll(resp.Body)
		resp.Body.Close()

		if resp.StatusCode == http.StatusOK {
			var parsed any
			if err := json.Unmarshal(body, &parsed); err != nil {
				fmt.Fprintf(os.Stderr, "API returned malformed JSON for page %d\n", page)
				os.Exit(1)
			}
			obj, ok := parsed.(map[string]any)
			if !ok || obj == nil {
				fmt.Fprintf(os.Stderr, "API returned malformed JSON for page %d\n", page)
				os.Exit(1)
			}
			return obj, nil
		}

		if retryableStatus[resp.StatusCode] {
			if attempt <= maxRetries {
				time.Sleep(time.Duration(baseBackoffMs*attempt) * time.Millisecond)
				continue
			}
			fmt.Fprintf(os.Stderr, "Failed to fetch page %d after retries: HTTP %d (transient error)\n", page, resp.StatusCode)
			os.Exit(1)
		}

		fmt.Fprintf(os.Stderr, "API returned non-retryable HTTP %d for page %d\n", resp.StatusCode, page)
		os.Exit(1)
	}

	return nil, fmt.Errorf("failed to fetch page %d after retries", page)
}

func fetchAllUsers(apiBaseURL string) map[string]*userAccumulator {
	usersById := make(map[string]*userAccumulator)
	page := 1
	totalPages := 1

	for page <= totalPages {
		payload, err := fetchPage(apiBaseURL, page)
		if err != nil {
			fmt.Fprintf(os.Stderr, "Error: %v\n", err)
			os.Exit(1)
		}
		totalPages = getInt(payload, "total_pages", 1)

		usersVal, ok := payload["users"]
		if !ok {
			page++
			continue
		}
		usersArr, ok := usersVal.([]any)
		if !ok {
			page++
			continue
		}

		for _, ue := range usersArr {
			userObj, ok := ue.(map[string]any)
			if !ok || userObj == nil {
				continue
			}
			if !isWellFormedUser(userObj) {
				continue
			}

			userID := getString(userObj, "id", "")
			userName := getString(userObj, "name", "")
			active := getBool(userObj, "active", false)

			acc, exists := usersById[userID]
			if !exists {
				acc = &userAccumulator{userID: userID, userName: userName, active: active}
				usersById[userID] = acc
			} else {
				if acc.userName == "" && userName != "" {
					acc.userName = userName
				}
				acc.active = acc.active || active
			}

			activitiesVal, ok := userObj["activities"]
			if !ok {
				continue
			}
			activitiesArr, ok := activitiesVal.([]any)
			if !ok {
				continue
			}
			for _, ae := range activitiesArr {
				actObj, ok := ae.(map[string]any)
				if !ok || actObj == nil {
					continue
				}
				actType := getString(actObj, "type", "")
				if strings.TrimSpace(actType) != "" {
					acc.activityTypes = append(acc.activityTypes, actType)
				}
			}
		}
		page++
	}

	return usersById
}

func transformRows(usersById map[string]*userAccumulator) []csvRow {
	var rows []csvRow

	for _, user := range usersById {
		if !user.active {
			continue
		}
		var loginCount, pageViewCount, downloadCount, logoutCount int
		for _, t := range user.activityTypes {
			switch t {
			case "login":
				loginCount++
			case "page_view":
				pageViewCount++
			case "download":
				downloadCount++
			case "logout":
				logoutCount++
			}
		}
		total := loginCount + pageViewCount + downloadCount + logoutCount
		rows = append(rows, csvRow{
			userID:        user.userID,
			userName:      user.userName,
			loginCount:    loginCount,
			pageViewCount: pageViewCount,
			downloadCount: downloadCount,
			logoutCount:   logoutCount,
			total:         total,
		})
	}

	sort.Slice(rows, func(i, j int) bool {
		if rows[i].total != rows[j].total {
			return rows[i].total > rows[j].total
		}
		if rows[i].userName != rows[j].userName {
			return rows[i].userName < rows[j].userName
		}
		return rows[i].userID < rows[j].userID
	})

	return rows
}

func writeCSV(rows []csvRow) {
	os.MkdirAll(outputDir, 0o755)
	f, err := os.Create(filepath.Clean(outputCSV))
	if err != nil {
		fmt.Fprintf(os.Stderr, "Failed to create CSV: %v\n", err)
		os.Exit(1)
	}
	defer f.Close()

	w := csv.NewWriter(f)
	w.Write([]string{"user_id", "user_name", "login_count", "page_view_count", "download_count", "logout_count"})
	for _, row := range rows {
		w.Write([]string{
			row.userID,
			row.userName,
			strconv.Itoa(row.loginCount),
			strconv.Itoa(row.pageViewCount),
			strconv.Itoa(row.downloadCount),
			strconv.Itoa(row.logoutCount),
		})
	}
	w.Flush()
	if err := w.Error(); err != nil {
		fmt.Fprintf(os.Stderr, "Failed to write CSV: %v\n", err)
		os.Exit(1)
	}
}

func main() {
	apiBaseURL := strings.TrimSpace(os.Getenv("API_BASE_URL"))
	if apiBaseURL == "" {
		apiBaseURL = defaultAPIBaseURL
	}
	apiBaseURL = trimTrailingSlash(apiBaseURL)
	if _, err := url.Parse(apiBaseURL); err != nil {
		fmt.Fprintf(os.Stderr, "Invalid API_BASE_URL: %v\n", err)
		os.Exit(1)
	}

	usersById := fetchAllUsers(apiBaseURL)
	rows := transformRows(usersById)
	writeCSV(rows)
}
GOEOF
