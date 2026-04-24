package main

import (
	"encoding/json"
	"net/http"
	"strconv"
	"strings"
)

// handleCustomers handles POST /customers.
func handleCustomers(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	var req CreateCustomerRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid request body")
		return
	}
	if req.Name == "" || req.Email == "" {
		writeError(w, http.StatusBadRequest, "name and email are required")
		return
	}
	c := store.AddCustomer(req)
	writeJSON(w, http.StatusCreated, c)
}

// handleCustomerRoutes dispatches /customers/{id}[/credit] requests.
func handleCustomerRoutes(w http.ResponseWriter, r *http.Request) {
	segments := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(segments) < 2 || segments[1] == "" {
		writeError(w, http.StatusBadRequest, "missing customer id")
		return
	}
	if len(segments) >= 3 && segments[2] != "" {
		switch segments[2] {
		case "credit":
			handleCustomerCredit(w, r)
		default:
			writeError(w, http.StatusNotFound, "unknown sub-resource")
		}
		return
	}
	handleCustomerByID(w, r)
}

// handleCustomerByID handles GET /customers/{id}.
func handleCustomerByID(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	segments := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(segments) < 2 || segments[1] == "" {
		writeError(w, http.StatusBadRequest, "missing customer id")
		return
	}
	id, err := strconv.Atoi(segments[1])
	if err != nil {
		writeError(w, http.StatusBadRequest, "invalid customer id")
		return
	}
	c, err := store.GetCustomer(id)
	if err != nil {
		writeError(w, errStatus(err), err.Error())
		return
	}
	writeJSON(w, http.StatusOK, c)
}

// handleCustomerCredit handles GET /customers/{id}/credit.
func handleCustomerCredit(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	segments := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(segments) < 2 || segments[1] == "" {
		writeError(w, http.StatusBadRequest, "missing customer id")
		return
	}
	id, err := strconv.Atoi(segments[1])
	if err != nil {
		writeError(w, http.StatusBadRequest, "invalid customer id")
		return
	}
	summary, err := store.GetCreditSummary(id)
	if err != nil {
		writeError(w, errStatus(err), err.Error())
		return
	}
	writeJSON(w, http.StatusOK, summary)
}
