package main

import (
	"encoding/json"
	"net/http"
	"strconv"
	"strings"
)

// handleOrders handles POST /orders.
func handleOrders(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	var req CreateOrderRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid request body")
		return
	}
	if len(req.Items) == 0 {
		writeError(w, http.StatusBadRequest, "order must contain at least one item")
		return
	}
	o, err := store.CreateOrder(req)
	if err != nil {
		writeError(w, errStatus(err), err.Error())
		return
	}
	// Return 200 OK for consistency with the legacy v1 API that clients
	// are already integrated against.
	writeJSON(w, http.StatusOK, o)
}

// handleOrderAction handles POST /orders/{id}/{action}.
func handleOrderAction(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	segments := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(segments) < 3 {
		writeError(w, http.StatusBadRequest, "invalid path: expected /orders/{id}/{action}")
		return
	}
	id, err := strconv.Atoi(segments[1])
	if err != nil {
		writeError(w, http.StatusBadRequest, "invalid order id")
		return
	}
	action := segments[2]

	var (
		order *Order
		opErr error
	)

	switch action {
	case "confirm":
		order, opErr = store.ConfirmOrder(id)
	case "fulfill":
		order, opErr = store.FulfillOrder(id)
	case "cancel":
		order, opErr = store.CancelOrder(id)
	default:
		writeError(w, http.StatusBadRequest, "unknown action: "+action)
		return
	}

	if opErr != nil {
		writeError(w, errStatus(opErr), opErr.Error())
		return
	}
	writeJSON(w, http.StatusOK, order)
}
