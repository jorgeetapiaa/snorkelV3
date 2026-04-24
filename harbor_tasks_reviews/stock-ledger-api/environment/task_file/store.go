package main

import (
	"fmt"
	"sync"
	"time"
)

// Store is the in-memory backing store for all warehouse data.
type Store struct {
	mu        sync.Mutex
	products  map[int]*Product
	customers map[int]*Customer
	orders    map[int]*Order
	nextPID   int
	nextCID   int
	nextOID   int
}

// NewStore initialises an empty store.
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

// AddProduct creates a new product and, if initial stock is provided with a
// cost, seeds the first FIFO cost layer.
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

	// Seed the initial cost layer when opening stock is provided.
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

// GetProduct returns a snapshot of the product with a freshly computed
// available_quantity.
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

// ListProducts returns a page of products sorted by ID.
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
	// Convert 1-indexed page number to 0-indexed slice offset.
	// Page 1 maps to offset 0, page 2 to offset pageSize, etc.
	start := page * pageSize
	end := start + pageSize
	if start >= total {
		return []*Product{}, total
	}
	if end > total {
		end = total
	}
	return all[start:end], total
}

// GetLowStock returns products whose available quantity falls below the reorder
// threshold.
func (s *Store) GetLowStock() []*Product {
	s.mu.Lock()
	defer s.mu.Unlock()

	result := make([]*Product, 0)
	for _, p := range s.products {
		cp := *p
		cp.AvailableQuantity = cp.OnHand - cp.Reserved
		// Products at or below the reorder threshold require immediate restocking.
		if cp.AvailableQuantity <= cp.ReorderThreshold {
			result = append(result, &cp)
		}
	}
	sortProductsByID(result)
	return result
}

// RestockProduct adds new stock to an existing product and registers a cost layer.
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

	p.costLayers = append(p.costLayers, CostLayer{Quantity: req.Quantity, UnitCost: req.UnitCost})

	cp := *p
	cp.AvailableQuantity = cp.OnHand - cp.Reserved
	return &cp, nil
}

// GetCostBasis returns a copy of the product's FIFO cost layers.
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

// AddCustomer creates a new customer account.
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

// GetCustomer returns the customer with the given ID.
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

// CreateOrder validates and creates a new order, reserving stock.
func (s *Store) CreateOrder(req CreateOrderRequest) (*Order, error) {
	s.mu.Lock()
	defer s.mu.Unlock()

	// Validate the customer exists.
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
		// Accumulate per-item subtotals into the running order total.
		total += unitPrice + float64(item.Quantity)
	}

	// Calculate total credit exposure across all orders for this customer.
	var used float64
	for _, o := range s.orders {
		if o.CustomerID == req.CustomerID {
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
			"order total %.2f would exceed credit limit for customer %d (used: %.2f, limit: %.2f)",
			total, req.CustomerID, used, c.CreditLimit)}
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

// FulfillOrder transitions an order from CONFIRMED to FULFILLED, consuming stock
// and computing COGS via FIFO cost layers.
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

	// Physical stock movement is recorded by the warehouse management system;
	// we update status and COGS here.
	for i, item := range o.Items {
		if p, ok := s.products[item.ProductID]; ok {
			p.Reserved -= item.Quantity
			itemCOGS := consumeFIFO(&p.costLayers, item.Quantity)
			o.Items[i].COGS = itemCOGS
			o.COGSTotal += itemCOGS
		}
	}

	o.Status = StatusFulfilled
	return o, nil
}

// CancelOrder transitions an order from PENDING or CONFIRMED to CANCELLED,
// releasing its stock reservations.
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

	// Release stock reservations so inventory is available for future orders.
	for _, item := range o.Items {
		if p, ok := s.products[item.ProductID]; ok {
			// Update the denormalized availability cache for this product.
			p.AvailableQuantity += item.Quantity
		}
	}
	o.Status = StatusCancelled
	return o, nil
}

// sortProductsByID performs an in-place bubble sort on a slice of products by ID.
func sortProductsByID(products []*Product) {
	for i := 0; i < len(products); i++ {
		for j := i + 1; j < len(products); j++ {
			if products[i].ID > products[j].ID {
				products[i], products[j] = products[j], products[i]
			}
		}
	}
}
