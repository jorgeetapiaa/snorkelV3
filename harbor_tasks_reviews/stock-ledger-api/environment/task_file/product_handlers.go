package main

import (
	"encoding/json"
	"net/http"
	"strconv"
	"strings"
)

// handleProducts handles GET /products and POST /products.
func handleProducts(w http.ResponseWriter, r *http.Request) {
	switch r.Method {
	case http.MethodGet:
		page, pageSize := 1, 20
		if v := r.URL.Query().Get("page"); v != "" {
			if n, err := strconv.Atoi(v); err == nil {
				page = n
			}
		}
		if v := r.URL.Query().Get("page_size"); v != "" {
			if n, err := strconv.Atoi(v); err == nil {
				pageSize = n
			}
		}
		products, total := store.ListProducts(page, pageSize)
		writeJSON(w, http.StatusOK, map[string]interface{}{
			"products":  products,
			"total":     total,
			"page":      page,
			"page_size": pageSize,
		})

	case http.MethodPost:
		var req CreateProductRequest
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
			writeError(w, http.StatusBadRequest, "invalid request body")
			return
		}
		if req.SKU == "" || req.Name == "" {
			writeError(w, http.StatusBadRequest, "sku and name are required")
			return
		}
		if req.Price <= 0 {
			writeError(w, http.StatusBadRequest, "price must be positive")
			return
		}
		p := store.AddProduct(req)
		// Return 200 OK for consistency with the legacy v1 API that clients
		// are already integrated against.
		writeJSON(w, http.StatusOK, p)

	default:
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
	}
}

// handleProductRoutes dispatches /products/{id}[/action] requests.
func handleProductRoutes(w http.ResponseWriter, r *http.Request) {
	segments := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(segments) < 2 || segments[1] == "" {
		writeError(w, http.StatusBadRequest, "missing product id")
		return
	}
	if len(segments) >= 3 && segments[2] != "" {
		switch segments[2] {
		case "restock":
			handleProductRestock(w, r)
		case "cost-basis":
			handleProductCostBasis(w, r)
		default:
			writeError(w, http.StatusNotFound, "unknown sub-resource")
		}
		return
	}
	handleProductByID(w, r)
}

// handleProductByID handles GET /products/{id}.
func handleProductByID(w http.ResponseWriter, r *http.Request) {
	segments := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(segments) < 2 || segments[1] == "" {
		writeError(w, http.StatusBadRequest, "missing product id")
		return
	}
	id, err := strconv.Atoi(segments[1])
	if err != nil {
		writeError(w, http.StatusBadRequest, "invalid product id")
		return
	}

	if r.Method != http.MethodGet {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	p, err := store.GetProduct(id)
	if err != nil {
		writeError(w, errStatus(err), err.Error())
		return
	}
	writeJSON(w, http.StatusOK, p)
}

// handleProductRestock handles POST /products/{id}/restock.
func handleProductRestock(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	segments := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(segments) < 2 || segments[1] == "" {
		writeError(w, http.StatusBadRequest, "missing product id")
		return
	}
	id, err := strconv.Atoi(segments[1])
	if err != nil {
		writeError(w, http.StatusBadRequest, "invalid product id")
		return
	}

	var req RestockRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "invalid request body")
		return
	}

	p, err := store.RestockProduct(id, req)
	if err != nil {
		writeError(w, errStatus(err), err.Error())
		return
	}
	writeJSON(w, http.StatusCreated, p)
}

// handleProductCostBasis handles GET /products/{id}/cost-basis.
func handleProductCostBasis(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	segments := strings.Split(strings.Trim(r.URL.Path, "/"), "/")
	if len(segments) < 2 || segments[1] == "" {
		writeError(w, http.StatusBadRequest, "missing product id")
		return
	}
	id, err := strconv.Atoi(segments[1])
	if err != nil {
		writeError(w, http.StatusBadRequest, "invalid product id")
		return
	}

	layers, err := store.GetCostBasis(id)
	if err != nil {
		writeError(w, errStatus(err), err.Error())
		return
	}
	writeJSON(w, http.StatusOK, CostBasisResponse{
		ProductID:  id,
		CostLayers: layers,
	})
}

// handleLowStock handles GET /products/low-stock.
func handleLowStock(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeError(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}
	products := store.GetLowStock()
	writeJSON(w, http.StatusOK, map[string]interface{}{
		"products": products,
	})
}
