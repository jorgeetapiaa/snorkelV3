package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"log"
	"math/rand"
	"net/http"
	"sync"
	"time"
)

const (
	port         = ":8082"
	secretString = "distributed-hash-cache-secret-key--#@!!~"
)

type HashRequest struct {
	PackageURL string `json:"package_url"`
	RepoURL    string `json:"repo_url"`
}

type HashResponse struct {
	Hash string `json:"hash"`
}

type HasherService struct {
	mu        sync.RWMutex
	callCount map[string]int
}

func NewHasherService() *HasherService {
	return &HasherService{
		callCount: make(map[string]int),
	}
}

func (h *HasherService) getKey(packageURL, repoURL string) string {
	return packageURL + repoURL
}

func (h *HasherService) incrementCallCount(key string) int {
	h.mu.Lock()
	defer h.mu.Unlock()
	h.callCount[key]++
	return h.callCount[key]
}

func (h *HasherService) generateHash(packageURL, repoURL string, iteration int) string {
	data := fmt.Sprintf("%s%s%s%d", packageURL, repoURL, secretString, iteration)

	hash := sha256.Sum256([]byte(data))
	return fmt.Sprintf("%x", hash)
}

func (h *HasherService) hashHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method == http.MethodGet {
		w.WriteHeader(http.StatusOK)
		w.Write([]byte("OK"))
		return
	}

	if r.Method != http.MethodPost {
		http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
		return
	}

	var req HashRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		http.Error(w, fmt.Sprintf("Invalid request: %v", err), http.StatusBadRequest)
		return
	}

	if req.PackageURL == "" || req.RepoURL == "" {
		http.Error(w, "package_url and repo_url are required", http.StatusBadRequest)
		return
	}

	key := h.getKey(req.PackageURL, req.RepoURL)

	// Sleep 1-3 seconds (random)
	sleepDuration := time.Duration(1+rand.Intn(2)) * time.Second
	time.Sleep(sleepDuration)

	iteration := h.incrementCallCount(key)

	hash := h.generateHash(req.PackageURL, req.RepoURL, iteration)

	response := HashResponse{Hash: hash}
	w.Header().Set("Content-Type", "application/json")
	if err := json.NewEncoder(w).Encode(response); err != nil {
		log.Printf("Error encoding response: %v", err)
		http.Error(w, "Internal server error", http.StatusInternalServerError)
		return
	}
}

func main() {
	hasher := NewHasherService()

	http.HandleFunc("/", hasher.hashHandler)

	log.Printf("Hasher service starting on port %s", port)
	log.Fatal(http.ListenAndServe(port, nil))
}
