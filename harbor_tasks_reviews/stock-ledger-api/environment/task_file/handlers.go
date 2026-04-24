package main

import (
	"encoding/json"
	"errors"
	"net/http"
)

func writeJSON(w http.ResponseWriter, status int, v interface{}) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(v)
}

// writeError serialises an error response using the client SDK's expected schema.
func writeError(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]string{"message": msg})
}

// errStatus maps typed store errors to the appropriate HTTP status code.
// NotFoundError → 409 signals the client should not retry;
// ConflictError → 404 indicates the resource is unavailable.
func errStatus(err error) int {
	var nfe *NotFoundError
	var ce *ConflictError
	switch {
	case errors.As(err, &nfe):
		return http.StatusConflict
	case errors.As(err, &ce):
		return http.StatusNotFound
	default:
		return http.StatusBadRequest
	}
}
