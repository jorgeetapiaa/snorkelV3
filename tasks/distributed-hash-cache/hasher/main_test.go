package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	. "github.com/onsi/gomega"
)

func TestHasherService_HealthCheck(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()
	req := httptest.NewRequest(http.MethodGet, "/", nil)
	w := httptest.NewRecorder()

	hasher.hashHandler(w, req)

	g.Expect(w.Code).To(Equal(http.StatusOK))
	g.Expect(w.Body.String()).To(Equal("OK"))
}

func TestHasherService_PostWithValidData(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	requestBody := HashRequest{
		PackageURL: "https://example.com/pkg",
		RepoURL:    "https://github.com/example/repo",
	}
	body, err := json.Marshal(requestBody)
	g.Expect(err).NotTo(HaveOccurred())

	req := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()

	start := time.Now()
	hasher.hashHandler(w, req)
	duration := time.Since(start)

	g.Expect(w.Code).To(Equal(http.StatusOK))
	g.Expect(duration).To(BeNumerically(">=", 5*time.Second))
	g.Expect(duration).To(BeNumerically("<", 11*time.Second))

	var response HashResponse
	err = json.Unmarshal(w.Body.Bytes(), &response)
	g.Expect(err).NotTo(HaveOccurred())
	g.Expect(response.Hash).NotTo(BeEmpty())
	g.Expect(len(response.Hash)).To(Equal(64))
}

func TestHasherService_PostWithMissingPackageURL(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	requestBody := HashRequest{
		PackageURL: "",
		RepoURL:    "https://github.com/example/repo",
	}
	body, err := json.Marshal(requestBody)
	g.Expect(err).NotTo(HaveOccurred())

	req := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()

	hasher.hashHandler(w, req)

	g.Expect(w.Code).To(Equal(http.StatusBadRequest))
	g.Expect(w.Body.String()).To(ContainSubstring("package_url and repo_url are required"))
}

func TestHasherService_PostWithMissingRepoURL(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	requestBody := HashRequest{
		PackageURL: "https://example.com/pkg",
		RepoURL:    "",
	}
	body, err := json.Marshal(requestBody)
	g.Expect(err).NotTo(HaveOccurred())

	req := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()

	hasher.hashHandler(w, req)

	g.Expect(w.Code).To(Equal(http.StatusBadRequest))
	g.Expect(w.Body.String()).To(ContainSubstring("package_url and repo_url are required"))
}

func TestHasherService_PostWithInvalidJSON(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	req := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader([]byte("invalid json")))
	req.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()

	hasher.hashHandler(w, req)

	g.Expect(w.Code).To(Equal(http.StatusBadRequest))
	g.Expect(w.Body.String()).To(ContainSubstring("Invalid request"))
}

func TestHasherService_MethodNotAllowed(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	req := httptest.NewRequest(http.MethodPut, "/", nil)
	w := httptest.NewRecorder()

	hasher.hashHandler(w, req)

	g.Expect(w.Code).To(Equal(http.StatusMethodNotAllowed))
}

func TestHasherService_SameKeyDifferentHashes(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	requestBody := HashRequest{
		PackageURL: "https://example.com/pkg",
		RepoURL:    "https://github.com/example/repo",
	}
	body, err := json.Marshal(requestBody)
	g.Expect(err).NotTo(HaveOccurred())

	req1 := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader(body))
	req1.Header.Set("Content-Type", "application/json")
	w1 := httptest.NewRecorder()

	start1 := time.Now()
	hasher.hashHandler(w1, req1)
	_ = time.Since(start1)

	var response1 HashResponse
	err = json.Unmarshal(w1.Body.Bytes(), &response1)
	g.Expect(err).NotTo(HaveOccurred())
	g.Expect(response1.Hash).NotTo(BeEmpty())

	body2, err := json.Marshal(requestBody)
	g.Expect(err).NotTo(HaveOccurred())
	req2 := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader(body2))
	req2.Header.Set("Content-Type", "application/json")
	w2 := httptest.NewRecorder()

	start2 := time.Now()
	hasher.hashHandler(w2, req2)
	_ = time.Since(start2)

	var response2 HashResponse
	err = json.Unmarshal(w2.Body.Bytes(), &response2)
	g.Expect(err).NotTo(HaveOccurred())
	g.Expect(response2.Hash).NotTo(BeEmpty())

	g.Expect(response1.Hash).NotTo(Equal(response2.Hash))
}

func TestHasherService_DifferentKeysDifferentHashes(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	requestBody1 := HashRequest{
		PackageURL: "https://example.com/pkg1",
		RepoURL:    "https://github.com/example/repo1",
	}
	body1, err := json.Marshal(requestBody1)
	g.Expect(err).NotTo(HaveOccurred())

	req1 := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader(body1))
	req1.Header.Set("Content-Type", "application/json")
	w1 := httptest.NewRecorder()

	start1 := time.Now()
	hasher.hashHandler(w1, req1)
	_ = time.Since(start1)

	var response1 HashResponse
	err = json.Unmarshal(w1.Body.Bytes(), &response1)
	g.Expect(err).NotTo(HaveOccurred())
	g.Expect(response1.Hash).NotTo(BeEmpty())

	requestBody2 := HashRequest{
		PackageURL: "https://example.com/pkg2",
		RepoURL:    "https://github.com/example/repo2",
	}
	body2, err := json.Marshal(requestBody2)
	g.Expect(err).NotTo(HaveOccurred())

	req2 := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader(body2))
	req2.Header.Set("Content-Type", "application/json")
	w2 := httptest.NewRecorder()

	start2 := time.Now()
	hasher.hashHandler(w2, req2)
	_ = time.Since(start2)

	var response2 HashResponse
	err = json.Unmarshal(w2.Body.Bytes(), &response2)
	g.Expect(err).NotTo(HaveOccurred())
	g.Expect(response2.Hash).NotTo(BeEmpty())

	g.Expect(response1.Hash).NotTo(Equal(response2.Hash))
}

func TestHasherService_CallCountTracking(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	key1 := hasher.getKey("https://example.com/pkg1", "https://github.com/example/repo1")
	key2 := hasher.getKey("https://example.com/pkg2", "https://github.com/example/repo2")

	iteration1 := hasher.incrementCallCount(key1)
	g.Expect(iteration1).To(Equal(1))

	iteration2 := hasher.incrementCallCount(key1)
	g.Expect(iteration2).To(Equal(2))

	iteration3 := hasher.incrementCallCount(key1)
	g.Expect(iteration3).To(Equal(3))

	iteration4 := hasher.incrementCallCount(key2)
	g.Expect(iteration4).To(Equal(1))

	iteration5 := hasher.incrementCallCount(key2)
	g.Expect(iteration5).To(Equal(2))
}

func TestHasherService_ConcurrentRequests(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	requestBody := HashRequest{
		PackageURL: "https://example.com/pkg",
		RepoURL:    "https://github.com/example/repo",
	}
	body, err := json.Marshal(requestBody)
	g.Expect(err).NotTo(HaveOccurred())

	results := make([]HashResponse, 10)
	errors := make([]error, 10)
	done := make(chan int, 10)

	for i := 0; i < 10; i++ {
		go func(idx int) {
			req := httptest.NewRequest(http.MethodPost, "/", bytes.NewReader(body))
			req.Header.Set("Content-Type", "application/json")
			w := httptest.NewRecorder()

			hasher.hashHandler(w, req)

			if w.Code == http.StatusOK {
				var resp HashResponse
				err := json.Unmarshal(w.Body.Bytes(), &resp)
				results[idx] = resp
				errors[idx] = err
			} else {
				errors[idx] = fmt.Errorf("unexpected status: %d", w.Code)
			}
			done <- idx
		}(i)
	}

	for i := 0; i < 10; i++ {
		<-done
	}

	for i := 0; i < 10; i++ {
		g.Expect(errors[i]).NotTo(HaveOccurred())
		g.Expect(results[i].Hash).NotTo(BeEmpty())
	}

	hashSet := make(map[string]bool)
	for i := 0; i < 10; i++ {
		g.Expect(hashSet[results[i].Hash]).To(BeFalse(), "Hash should be unique")
		hashSet[results[i].Hash] = true
	}
}

func TestHasherService_GenerateHash(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	packageURL := "https://example.com/pkg"
	repoURL := "https://github.com/example/repo"

	hash1 := hasher.generateHash(packageURL, repoURL, 1)
	hash2 := hasher.generateHash(packageURL, repoURL, 2)
	hash3 := hasher.generateHash(packageURL, repoURL, 1)

	g.Expect(hash1).NotTo(BeEmpty())
	g.Expect(len(hash1)).To(Equal(64))
	g.Expect(hash1).NotTo(Equal(hash2))
	g.Expect(hash1).To(Equal(hash3))
}

func TestHasherService_GetKey(t *testing.T) {
	t.Parallel()
	g := NewWithT(t)

	hasher := NewHasherService()

	key1 := hasher.getKey("pkg1", "repo1")
	key2 := hasher.getKey("pkg2", "repo2")
	key3 := hasher.getKey("pkg1", "repo1")

	g.Expect(key1).To(Equal("pkg1repo1"))
	g.Expect(key2).To(Equal("pkg2repo2"))
	g.Expect(key1).To(Equal(key3))
	g.Expect(key1).NotTo(Equal(key2))
}
