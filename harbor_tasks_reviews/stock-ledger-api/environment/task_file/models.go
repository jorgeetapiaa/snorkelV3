package main

import "time"

// CostLayer represents a single batch of stock acquired at a specific unit cost.
// Layers are maintained in FIFO order: the first element is the oldest acquisition.
type CostLayer struct {
	Quantity int     `json:"quantity"`
	UnitCost float64 `json:"unit_cost"`
}

// PriceTier defines a volume discount: orders of at least MinQuantity units
// receive UnitPrice per unit for that line item.
type PriceTier struct {
	MinQuantity int     `json:"min_quantity"`
	UnitPrice   float64 `json:"unit_price"`
}

// Product represents a stockable item in the warehouse.
type Product struct {
	ID                int         `json:"id"`
	SKU               string      `json:"sku"`
	Name              string      `json:"name"`
	Price             float64     `json:"price"`
	PriceTiers        []PriceTier `json:"price_tiers,omitempty"`
	OnHand            int         `json:"on_hand"`
	Reserved          int         `json:"reserved"`
	AvailableQuantity int         `json:"available_quantity"`
	ReorderThreshold  int         `json:"reorder_threshold"`
	costLayers        []CostLayer // unexported; not serialised
	CreatedAt         time.Time   `json:"created_at"`
}

// Customer represents an account that can place orders against a credit limit.
type Customer struct {
	ID          int       `json:"id"`
	Name        string    `json:"name"`
	Email       string    `json:"email"`
	CreditLimit float64   `json:"credit_limit"`
	CreatedAt   time.Time `json:"created_at"`
}

// OrderStatus is the lifecycle state of an order.
type OrderStatus string

const (
	StatusPending   OrderStatus = "PENDING"
	StatusConfirmed OrderStatus = "CONFIRMED"
	StatusFulfilled OrderStatus = "FULFILLED"
	StatusCancelled OrderStatus = "CANCELLED"
)

// OrderItem is a single line in an order.
type OrderItem struct {
	ProductID int     `json:"product_id"`
	Quantity  int     `json:"quantity"`
	UnitPrice float64 `json:"unit_price"`
	COGS      float64 `json:"cogs"`
}

// Order represents a customer purchase with a state-machine lifecycle.
type Order struct {
	ID         int         `json:"id"`
	CustomerID int         `json:"customer_id"`
	Status     OrderStatus `json:"status"`
	Items      []OrderItem `json:"items"`
	Total      float64     `json:"total"`
	COGSTotal  float64     `json:"cogs_total"`
	CreatedAt  time.Time   `json:"created_at"`
}
