#!/usr/bin/env bash
set -euo pipefail
cd /app

###############################################################################
# solve.sh — Fix all 12 bugs in the Stock Ledger API
#
# handlers.go (2 bugs):
#   B1  writeError uses "message" key — must be "error"
#   B2  errStatus swaps NotFoundError→409 and ConflictError→404 — swap back
#
# product_handlers.go (1 bug):
#   B3  POST /products returns 200 — must be 201 Created
#
# order_handlers.go (1 bug):
#   B5  POST /orders returns 200 — must be 201 Created
#
# pricing.go (1 bug):
#   B8  applyPriceTiers uses strict < instead of <= for tier boundary
#
# store.go (7 bugs):
#   B9  ListProducts pagination start = page*pageSize — must be (page-1)*pageSize
#   B10 GetLowStock uses <= threshold — must use strict <
#   B11b CreateOrder total uses + instead of * (addition vs multiplication)
#   B14 FulfillOrder does not decrement p.OnHand
#   B17 CancelOrder does not decrement p.Reserved (increments AvailableQuantity instead)
#   B19 CreateOrder credit check includes FULFILLED/CANCELLED orders
#   B21 RestockProduct does not increment p.OnHand
###############################################################################

###############################################################################
# handlers.go — fix B1, B2
###############################################################################
cat > handlers.go << 'GOEOF'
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

// Fix B1: use "error" key (not "message").
func writeError(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]string{"error": msg})
}

// Fix B2: NotFoundError → 404, ConflictError → 409.
func errStatus(err error) int {
	var nfe *NotFoundError
	var ce *ConflictError
	switch {
	case errors.As(err, &nfe):
		return http.StatusNotFound
	case errors.As(err, &ce):
		return http.StatusConflict
	default:
		return http.StatusBadRequest
	}
}
GOEOF

###############################################################################
# product_handlers.go — fix B3
###############################################################################
cat > product_handlers.go << 'GOEOF'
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
		writeJSON(w, http.StatusCreated, p) // Fix B3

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
GOEOF

###############################################################################
# customer_handlers.go — no bugs; rewrite for consistency
###############################################################################
cat > customer_handlers.go << 'GOEOF'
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
GOEOF

###############################################################################
# order_handlers.go — fix B5
###############################################################################
cat > order_handlers.go << 'GOEOF'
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
	writeJSON(w, http.StatusCreated, o) // Fix B5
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
GOEOF

###############################################################################
# pricing.go — fix B8
###############################################################################
cat > pricing.go << 'GOEOF'
package main

// applyPriceTiers selects the best applicable unit price for the given quantity.
// Fix B8: use <= so the boundary quantity activates the tier.
func applyPriceTiers(basePrice float64, tiers []PriceTier, quantity int) float64 {
	best := basePrice
	bestMin := -1
	for _, tier := range tiers {
		if tier.MinQuantity <= quantity && tier.MinQuantity > bestMin {
			bestMin = tier.MinQuantity
			best = tier.UnitPrice
		}
	}
	return best
}
GOEOF

###############################################################################
# store.go — fix B9, B10, B11b, B14, B17, B19, B21
###############################################################################
cat > store.go << 'GOEOF'
package main

import (
	"fmt"
	"sync"
	"time"
)

type Store struct {
	mu        sync.Mutex
	products  map[int]*Product
	customers map[int]*Customer
	orders    map[int]*Order
	nextPID   int
	nextCID   int
	nextOID   int
}

func NewStore() *Store {
	return &Store{
		products:  make(map[int]*Product),
		customers: make(map[int]*Customer),
		orders:    make(map[int]*Order),
		nextPID:   1,
		nextCID:   1,
		nextOID:   1,
	}
}

func (s *Store) AddProduct(req CreateProductRequest) *Product {
	s.mu.Lock()
	defer s.mu.Unlock()

	p := &Product{
		ID:               s.nextPID,
		SKU:              req.SKU,
		Name:             req.Name,
		Price:            req.Price,
		PriceTiers:       req.PriceTiers,
		OnHand:           req.OnHand,
		Reserved:         0,
		ReorderThreshold: req.ReorderThreshold,
		CreatedAt:        time.Now().UTC(),
	}
	p.AvailableQuantity = p.OnHand - p.Reserved

	if req.OnHand > 0 && req.UnitCost > 0 {
		p.costLayers = append(p.costLayers, CostLayer{
			Quantity: req.OnHand,
			UnitCost: req.UnitCost,
		})
	}

	s.products[p.ID] = p
	s.nextPID++
	return p
}

func (s *Store) GetProduct(id int) (*Product, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	p, ok := s.products[id]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("product %d not found", id)}
	}
	cp := *p
	cp.AvailableQuantity = cp.OnHand - cp.Reserved
	return &cp, nil
}

// Fix B9: use (page-1)*pageSize for 1-indexed pagination.
func (s *Store) ListProducts(page, pageSize int) ([]*Product, int) {
	s.mu.Lock()
	defer s.mu.Unlock()

	if page < 1 {
		page = 1
	}
	all := make([]*Product, 0, len(s.products))
	for _, p := range s.products {
		cp := *p
		cp.AvailableQuantity = cp.OnHand - cp.Reserved
		all = append(all, &cp)
	}
	sortProductsByID(all)

	total := len(all)
	start := (page - 1) * pageSize
	end := start + pageSize
	if start >= total {
		return []*Product{}, total
	}
	if end > total {
		end = total
	}
	return all[start:end], total
}

// Fix B10: use strict < (not <=).
func (s *Store) GetLowStock() []*Product {
	s.mu.Lock()
	defer s.mu.Unlock()

	result := make([]*Product, 0)
	for _, p := range s.products {
		cp := *p
		cp.AvailableQuantity = cp.OnHand - cp.Reserved
		if cp.AvailableQuantity < cp.ReorderThreshold {
			result = append(result, &cp)
		}
	}
	sortProductsByID(result)
	return result
}

// Fix B21: increment p.OnHand.
func (s *Store) RestockProduct(id int, req RestockRequest) (*Product, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	p, ok := s.products[id]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("product %d not found", id)}
	}
	if req.Quantity <= 0 {
		return nil, &ValidationError{msg: "restock quantity must be positive"}
	}
	if req.UnitCost <= 0 {
		return nil, &ValidationError{msg: "restock unit_cost must be positive"}
	}

	p.OnHand += req.Quantity
	p.costLayers = append(p.costLayers, CostLayer{Quantity: req.Quantity, UnitCost: req.UnitCost})

	cp := *p
	cp.AvailableQuantity = cp.OnHand - cp.Reserved
	return &cp, nil
}

func (s *Store) GetCostBasis(id int) ([]CostLayer, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	p, ok := s.products[id]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("product %d not found", id)}
	}
	layers := make([]CostLayer, len(p.costLayers))
	copy(layers, p.costLayers)
	return layers, nil
}

func (s *Store) AddCustomer(req CreateCustomerRequest) *Customer {
	s.mu.Lock()
	defer s.mu.Unlock()

	c := &Customer{
		ID:          s.nextCID,
		Name:        req.Name,
		Email:       req.Email,
		CreditLimit: req.CreditLimit,
		CreatedAt:   time.Now().UTC(),
	}
	s.customers[c.ID] = c
	s.nextCID++
	return c
}

func (s *Store) GetCustomer(id int) (*Customer, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	c, ok := s.customers[id]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("customer %d not found", id)}
	}
	cp := *c
	return &cp, nil
}

// GetCreditSummary returns the credit utilisation for a customer.
func (s *Store) GetCreditSummary(customerID int) (*CreditSummary, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	c, ok := s.customers[customerID]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("customer %d not found", customerID)}
	}

	var used float64
	for _, o := range s.orders {
		if o.CustomerID == customerID &&
			(o.Status == StatusPending || o.Status == StatusConfirmed) {
			used += o.Total
		}
	}

	return &CreditSummary{
		CustomerID:      customerID,
		CreditLimit:     c.CreditLimit,
		CreditUsed:      used,
		CreditAvailable: c.CreditLimit - used,
	}, nil
}

// consumeFIFO removes `quantity` units from the cost layer slice and returns
// the total cost (COGS) of the consumed units.
func consumeFIFO(layers *[]CostLayer, quantity int) float64 {
	var cogs float64
	remaining := quantity
	var result []CostLayer

	for _, layer := range *layers {
		if remaining <= 0 {
			result = append(result, layer)
			continue
		}
		consumed := layer.Quantity
		if consumed > remaining {
			consumed = remaining
		}
		remaining -= consumed
		cogs += layer.UnitCost * float64(consumed)
		leftover := layer.Quantity - consumed
		if leftover > 0 {
			result = append(result, CostLayer{Quantity: leftover, UnitCost: layer.UnitCost})
		}
	}
	*layers = result
	return cogs
}

// Fix B11b, B19.
func (s *Store) CreateOrder(req CreateOrderRequest) (*Order, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	c, ok := s.customers[req.CustomerID]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("customer %d not found", req.CustomerID)}
	}

	for _, item := range req.Items {
		if item.Quantity <= 0 {
			return nil, &ValidationError{msg: fmt.Sprintf(
				"item quantity must be a positive integer, got %d", item.Quantity)}
		}
	}

	for _, item := range req.Items {
		p, ok := s.products[item.ProductID]
		if !ok {
			return nil, &NotFoundError{msg: fmt.Sprintf("product %d not found", item.ProductID)}
		}
		avail := p.OnHand - p.Reserved
		if avail < item.Quantity {
			return nil, fmt.Errorf("insufficient stock for product %d: available %d, requested %d",
				item.ProductID, avail, item.Quantity)
		}
	}

	items := make([]OrderItem, 0, len(req.Items))
	total := 0.0
	for _, item := range req.Items {
		p := s.products[item.ProductID]
		p.Reserved += item.Quantity
		unitPrice := applyPriceTiers(p.Price, p.PriceTiers, item.Quantity)
		items = append(items, OrderItem{
			ProductID: item.ProductID,
			Quantity:  item.Quantity,
			UnitPrice: unitPrice,
		})
		total += unitPrice * float64(item.Quantity)
	}

	var used float64
	for _, o := range s.orders {
		if o.CustomerID == req.CustomerID &&
			(o.Status == StatusPending || o.Status == StatusConfirmed) {
			used += o.Total
		}
	}
	if used+total > c.CreditLimit {
		for _, item := range req.Items {
			if p, pok := s.products[item.ProductID]; pok {
				p.Reserved -= item.Quantity
			}
		}
		return nil, &ConflictError{msg: fmt.Sprintf(
			"order total %.2f would exceed credit limit for customer %d", total, req.CustomerID)}
	}

	o := &Order{
		ID:         s.nextOID,
		CustomerID: req.CustomerID,
		Status:     StatusPending,
		Items:      items,
		Total:      total,
		CreatedAt:  time.Now().UTC(),
	}
	s.orders[o.ID] = o
	s.nextOID++
	return o, nil
}

// ConfirmOrder transitions an order from PENDING to CONFIRMED.
func (s *Store) ConfirmOrder(id int) (*Order, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	o, ok := s.orders[id]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("order %d not found", id)}
	}
	if o.Status != StatusPending {
		return nil, &ConflictError{msg: fmt.Sprintf("order %d is %s, must be PENDING to confirm", id, o.Status)}
	}
	o.Status = StatusConfirmed
	return o, nil
}

// Fix B14.
func (s *Store) FulfillOrder(id int) (*Order, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	o, ok := s.orders[id]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("order %d not found", id)}
	}
	if o.Status != StatusConfirmed {
		return nil, &ConflictError{msg: fmt.Sprintf("order %d is %s, must be CONFIRMED to fulfill", id, o.Status)}
	}

	for i, item := range o.Items {
		if p, ok := s.products[item.ProductID]; ok {
			p.OnHand -= item.Quantity
			p.Reserved -= item.Quantity
			itemCOGS := consumeFIFO(&p.costLayers, item.Quantity)
			o.Items[i].COGS = itemCOGS
			o.COGSTotal += itemCOGS
		}
	}

	o.Status = StatusFulfilled
	return o, nil
}

// Fix B17.
func (s *Store) CancelOrder(id int) (*Order, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	o, ok := s.orders[id]
	if !ok {
		return nil, &NotFoundError{msg: fmt.Sprintf("order %d not found", id)}
	}
	if o.Status == StatusFulfilled || o.Status == StatusCancelled {
		return nil, &ConflictError{msg: fmt.Sprintf("order %d is %s, cannot be cancelled", id, o.Status)}
	}

	for _, item := range o.Items {
		if p, ok := s.products[item.ProductID]; ok {
			p.Reserved -= item.Quantity
		}
	}
	o.Status = StatusCancelled
	return o, nil
}

func sortProductsByID(products []*Product) {
	for i := 0; i < len(products); i++ {
		for j := i + 1; j < len(products); j++ {
			if products[i].ID > products[j].ID {
				products[i], products[j] = products[j], products[i]
			}
		}
	}
}
GOEOF

go build -o server . && echo "All 12 bugs fixed."
