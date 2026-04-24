package main

// CreateProductRequest is the payload for POST /products.
type CreateProductRequest struct {
	SKU              string      `json:"sku"`
	Name             string      `json:"name"`
	Price            float64     `json:"price"`
	PriceTiers       []PriceTier `json:"price_tiers,omitempty"`
	OnHand           int         `json:"on_hand"`
	UnitCost         float64     `json:"unit_cost"`
	ReorderThreshold int         `json:"reorder_threshold"`
}

// RestockRequest is the payload for POST /products/{id}/restock.
type RestockRequest struct {
	Quantity int     `json:"quantity"`
	UnitCost float64 `json:"unit_cost"`
}

// CreateCustomerRequest is the payload for POST /customers.
type CreateCustomerRequest struct {
	Name        string  `json:"name"`
	Email       string  `json:"email"`
	CreditLimit float64 `json:"credit_limit"`
}

// CreateOrderRequest is the payload for POST /orders.
type CreateOrderRequest struct {
	CustomerID int `json:"customer_id"`
	Items      []struct {
		ProductID int `json:"product_id"`
		Quantity  int `json:"quantity"`
	} `json:"items"`
}

// CreditSummary is the response for GET /customers/{id}/credit.
type CreditSummary struct {
	CustomerID      int     `json:"customer_id"`
	CreditLimit     float64 `json:"credit_limit"`
	CreditUsed      float64 `json:"credit_used"`
	CreditAvailable float64 `json:"credit_available"`
}

// CostBasisResponse is the response for GET /products/{id}/cost-basis.
type CostBasisResponse struct {
	ProductID  int         `json:"product_id"`
	CostLayers []CostLayer `json:"cost_layers"`
}
