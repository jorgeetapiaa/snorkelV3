#!/bin/bash
set -euo pipefail

mkdir -p /app/cmd /app/build /app/output

cat > /app/cmd/main.go << 'GO'
package main

import (
	"encoding/json"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

type StockEntry struct {
	ProductID string `json:"product_id"`
	Quantity  int    `json:"quantity"`
}

type Warehouse struct {
	WarehouseID string       `json:"warehouse_id"`
	Location    string       `json:"location"`
	Stock       []StockEntry `json:"stock"`
}

type Order struct {
	OrderID     string `json:"order_id"`
	ProductID   string `json:"product_id"`
	Quantity    int    `json:"quantity"`
	Priority    int    `json:"priority"`
	Destination string `json:"destination"`
}

type OrderBatch struct {
	Orders []Order `json:"orders"`
}

type Route struct {
	FromWarehouse string  `json:"from_warehouse"`
	ToDestination string  `json:"to_destination"`
	CostPerUnit   float64 `json:"cost_per_unit"`
}

type RoutesFile struct {
	Routes []Route `json:"routes"`
}

type ReservedEntry struct {
	WarehouseID string `json:"warehouse_id"`
	ProductID   string `json:"product_id"`
	ReservedQty int    `json:"reserved_qty"`
}

type Config struct {
	SplitPolicy     string          `json:"split_policy"`
	ReservedStock   []ReservedEntry `json:"reserved_stock"`
	BulkThreshold   int             `json:"bulk_threshold"`
	BulkDiscountPct float64         `json:"bulk_discount_pct"`
}

type Product struct {
	ProductID    string  `json:"product_id"`
	Name         string  `json:"name"`
	UnitWeightKg float64 `json:"unit_weight_kg"`
}

type ProductsFile struct {
	Products []Product `json:"products"`
}

type Shipment struct {
	CostPerUnit float64 `json:"cost_per_unit"`
	LineCost    float64 `json:"line_cost"`
	Quantity    int     `json:"quantity"`
	WarehouseID string  `json:"warehouse_id"`
}

type Allocation struct {
	BulkDiscountApplied bool       `json:"bulk_discount_applied"`
	OrderID             string     `json:"order_id"`
	ProductID           string     `json:"product_id"`
	RequestedQty        int        `json:"requested_qty"`
	Shipments           []Shipment `json:"shipments"`
	Status              string     `json:"status"`
	TotalCost           float64    `json:"total_cost"`
}

type Violation struct {
	Details   string `json:"details"`
	OrderID   string `json:"order_id"`
	ProductID string `json:"product_id"`
	Type      string `json:"type"`
}

type WarehouseUtil struct {
	Allocated      int     `json:"allocated"`
	InitialStock   int     `json:"initial_stock"`
	Remaining      int     `json:"remaining"`
	UtilizationPct float64 `json:"utilization_pct"`
}

type Summary struct {
	FulfilledCount         int     `json:"fulfilled_count"`
	LeastUtilizedWarehouse string  `json:"least_utilized_warehouse"`
	MostUtilizedWarehouse  string  `json:"most_utilized_warehouse"`
	PartialCount           int     `json:"partial_count"`
	TotalItemsShipped      int     `json:"total_items_shipped"`
	TotalOrders            int     `json:"total_orders"`
	TotalShippingCost      float64 `json:"total_shipping_cost"`
	UnfulfilledCount       int     `json:"unfulfilled_count"`
}

type Report struct {
	Allocations          []Allocation                `json:"allocations"`
	Summary              Summary                     `json:"summary"`
	Violations           []Violation                 `json:"violations"`
	WarehouseUtilization map[string]*WarehouseUtil    `json:"warehouse_utilization"`
}

func roundTwo(v float64) float64 {
	return math.Round(v*100) / 100
}

func readJSON(path string, out interface{}) error {
	data, err := os.ReadFile(path)
	if err != nil {
		return fmt.Errorf("read %s: %w", path, err)
	}
	if err := json.Unmarshal(data, out); err != nil {
		return fmt.Errorf("parse %s: %w", path, err)
	}
	return nil
}

func loadWarehouses(dir string) ([]Warehouse, error) {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return nil, fmt.Errorf("read warehouses dir: %w", err)
	}
	var names []string
	for _, entry := range entries {
		if entry.IsDir() || !strings.HasSuffix(entry.Name(), ".json") {
			continue
		}
		names = append(names, entry.Name())
	}
	sort.Strings(names)
	var warehouses []Warehouse
	for _, name := range names {
		var wh Warehouse
		if err := readJSON(filepath.Join(dir, name), &wh); err != nil {
			return nil, err
		}
		warehouses = append(warehouses, wh)
	}
	return warehouses, nil
}

func loadOrders(dir string) ([]Order, error) {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return nil, fmt.Errorf("read orders dir: %w", err)
	}
	var allOrders []Order
	for _, entry := range entries {
		if entry.IsDir() || !strings.HasSuffix(entry.Name(), ".json") {
			continue
		}
		var batch OrderBatch
		if err := readJSON(filepath.Join(dir, entry.Name()), &batch); err != nil {
			return nil, err
		}
		allOrders = append(allOrders, batch.Orders...)
	}
	return allOrders, nil
}

func loadRoutes(dir string) ([]Route, error) {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return nil, fmt.Errorf("read routes dir: %w", err)
	}
	var allRoutes []Route
	for _, entry := range entries {
		if entry.IsDir() || !strings.HasSuffix(entry.Name(), ".json") {
			continue
		}
		var rf RoutesFile
		if err := readJSON(filepath.Join(dir, entry.Name()), &rf); err != nil {
			return nil, err
		}
		allRoutes = append(allRoutes, rf.Routes...)
	}
	return allRoutes, nil
}

func main() {
	if len(os.Args) != 3 {
		fmt.Fprintf(os.Stderr, "usage: freightalloc <data_dir> <output_dir>\n")
		os.Exit(1)
	}
	dataDir := os.Args[1]
	outDir := os.Args[2]

	warehouses, err := loadWarehouses(filepath.Join(dataDir, "warehouses"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(2)
	}

	orders, err := loadOrders(filepath.Join(dataDir, "orders"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(2)
	}

	routes, err := loadRoutes(filepath.Join(dataDir, "routes"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(2)
	}

	var config Config
	if err := readJSON(filepath.Join(dataDir, "config.json"), &config); err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(2)
	}

	var productsFile ProductsFile
	if err := readJSON(filepath.Join(dataDir, "products.json"), &productsFile); err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(2)
	}

	validProducts := make(map[string]bool)
	for _, p := range productsFile.Products {
		validProducts[p.ProductID] = true
	}

	// Build route lookup: (warehouse, destination) -> cheapest cost
	type routeKey struct {
		warehouse   string
		destination string
	}
	routeMap := make(map[routeKey]float64)
	for _, r := range routes {
		key := routeKey{r.FromWarehouse, r.ToDestination}
		if existing, ok := routeMap[key]; !ok || r.CostPerUnit < existing {
			routeMap[key] = r.CostPerUnit
		}
	}

	// Build initial stock: warehouse -> product -> quantity
	initialStock := make(map[string]map[string]int)
	for _, wh := range warehouses {
		initialStock[wh.WarehouseID] = make(map[string]int)
		for _, s := range wh.Stock {
			initialStock[wh.WarehouseID][s.ProductID] = s.Quantity
		}
	}

	// Build reserved stock: warehouse -> product -> reserved qty
	reserved := make(map[string]map[string]int)
	for _, r := range config.ReservedStock {
		if reserved[r.WarehouseID] == nil {
			reserved[r.WarehouseID] = make(map[string]int)
		}
		reserved[r.WarehouseID][r.ProductID] += r.ReservedQty
	}

	// Track cumulative allocations: warehouse -> product -> allocated qty
	allocated := make(map[string]map[string]int)
	for _, wh := range warehouses {
		allocated[wh.WarehouseID] = make(map[string]int)
	}

	// Sort orders by (priority asc, order_id asc)
	sort.Slice(orders, func(i, j int) bool {
		if orders[i].Priority != orders[j].Priority {
			return orders[i].Priority < orders[j].Priority
		}
		return orders[i].OrderID < orders[j].OrderID
	})

	var allocations []Allocation
	var violations []Violation
	totalItemsShipped := 0
	totalShippingCost := 0.0
	fulfilledCount := 0
	partialCount := 0
	unfulfilledCount := 0

	for _, order := range orders {
		if !validProducts[order.ProductID] {
			violations = append(violations, Violation{
				Details:   "product not found in catalog",
				OrderID:   order.OrderID,
				ProductID: order.ProductID,
				Type:      "invalid_product",
			})
			allocations = append(allocations, Allocation{
				BulkDiscountApplied: false,
				OrderID:             order.OrderID,
				ProductID:           order.ProductID,
				RequestedQty:        order.Quantity,
				Shipments:           []Shipment{},
				Status:              "unfulfilled",
				TotalCost:           0,
			})
			unfulfilledCount++
			continue
		}

		// Find candidate warehouses with available stock and a route
		type candidate struct {
			warehouseID string
			available   int
			costPerUnit float64
		}
		var candidates []candidate
		for _, wh := range warehouses {
			stock := initialStock[wh.WarehouseID][order.ProductID]
			res := 0
			if reserved[wh.WarehouseID] != nil {
				res = reserved[wh.WarehouseID][order.ProductID]
			}
			alloc := allocated[wh.WarehouseID][order.ProductID]
			avail := stock - res - alloc
			if avail <= 0 {
				continue
			}
			rk := routeKey{wh.WarehouseID, order.Destination}
			cost, hasRoute := routeMap[rk]
			if !hasRoute {
				continue
			}
			candidates = append(candidates, candidate{wh.WarehouseID, avail, cost})
		}

		// Sort by cost ascending, then warehouse_id for determinism
		sort.Slice(candidates, func(i, j int) bool {
			if candidates[i].costPerUnit != candidates[j].costPerUnit {
				return candidates[i].costPerUnit < candidates[j].costPerUnit
			}
			return candidates[i].warehouseID < candidates[j].warehouseID
		})

		remaining := order.Quantity
		var shipments []Shipment
		subtotal := 0.0

		for _, cand := range candidates {
			if remaining <= 0 {
				break
			}
			qty := cand.available
			if qty > remaining {
				qty = remaining
			}
			lineCost := float64(qty) * cand.costPerUnit
			shipments = append(shipments, Shipment{
				CostPerUnit: cand.costPerUnit,
				LineCost:    lineCost,
				Quantity:    qty,
				WarehouseID: cand.warehouseID,
			})
			subtotal += lineCost
			allocated[cand.warehouseID][order.ProductID] += qty
			remaining -= qty
		}

		// Sort shipments by warehouse_id
		sort.Slice(shipments, func(i, j int) bool {
			return shipments[i].WarehouseID < shipments[j].WarehouseID
		})

		shipped := order.Quantity - remaining
		bulkApplied := order.Quantity >= config.BulkThreshold
		finalCost := subtotal
		if bulkApplied {
			finalCost = subtotal * (1.0 - config.BulkDiscountPct/100.0)
		}
		finalCost = roundTwo(finalCost)

		var status string
		if remaining == 0 {
			status = "fulfilled"
			fulfilledCount++
		} else if shipped > 0 {
			status = "partial"
			partialCount++
		} else {
			status = "unfulfilled"
			unfulfilledCount++
		}

		totalItemsShipped += shipped
		totalShippingCost += finalCost

		alloc := Allocation{
			BulkDiscountApplied: bulkApplied,
			OrderID:             order.OrderID,
			ProductID:           order.ProductID,
			RequestedQty:        order.Quantity,
			Shipments:           shipments,
			Status:              status,
			TotalCost:           finalCost,
		}
		if alloc.Shipments == nil {
			alloc.Shipments = []Shipment{}
		}
		allocations = append(allocations, alloc)
	}

	// Sort allocations by order_id
	sort.Slice(allocations, func(i, j int) bool {
		return allocations[i].OrderID < allocations[j].OrderID
	})

	// Sort violations by order_id
	sort.Slice(violations, func(i, j int) bool {
		return violations[i].OrderID < violations[j].OrderID
	})

	// Compute warehouse utilization
	whUtil := make(map[string]*WarehouseUtil)
	for _, wh := range warehouses {
		total := 0
		for _, s := range wh.Stock {
			total += s.Quantity
		}
		alloc := 0
		for _, qty := range allocated[wh.WarehouseID] {
			alloc += qty
		}
		rem := total - alloc
		var pct float64
		if total > 0 {
			pct = roundTwo(float64(alloc) / float64(total) * 100.0)
		}
		whUtil[wh.WarehouseID] = &WarehouseUtil{
			Allocated:      alloc,
			InitialStock:   total,
			Remaining:      rem,
			UtilizationPct: pct,
		}
	}

	// Find most/least utilized warehouses
	var whIDs []string
	for whID := range whUtil {
		whIDs = append(whIDs, whID)
	}
	sort.Strings(whIDs)

	mostUtil := whIDs[0]
	leastUtil := whIDs[0]
	for _, whID := range whIDs {
		if whUtil[whID].UtilizationPct > whUtil[mostUtil].UtilizationPct {
			mostUtil = whID
		} else if whUtil[whID].UtilizationPct == whUtil[mostUtil].UtilizationPct && whID < mostUtil {
			mostUtil = whID
		}
		if whUtil[whID].UtilizationPct < whUtil[leastUtil].UtilizationPct {
			leastUtil = whID
		} else if whUtil[whID].UtilizationPct == whUtil[leastUtil].UtilizationPct && whID < leastUtil {
			leastUtil = whID
		}
	}

	report := Report{
		Allocations: allocations,
		Summary: Summary{
			FulfilledCount:         fulfilledCount,
			LeastUtilizedWarehouse: leastUtil,
			MostUtilizedWarehouse:  mostUtil,
			PartialCount:           partialCount,
			TotalItemsShipped:      totalItemsShipped,
			TotalOrders:            len(orders),
			TotalShippingCost:      roundTwo(totalShippingCost),
			UnfulfilledCount:       unfulfilledCount,
		},
		Violations:           violations,
		WarehouseUtilization: whUtil,
	}

	if report.Allocations == nil {
		report.Allocations = []Allocation{}
	}
	if report.Violations == nil {
		report.Violations = []Violation{}
	}

	if err := os.MkdirAll(outDir, 0755); err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(2)
	}

	data, err := json.MarshalIndent(report, "", "  ")
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(2)
	}
	data = append(data, '\n')

	if err := os.WriteFile(filepath.Join(outDir, "report.json"), data, 0644); err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(2)
	}
}
GO

cd /app/cmd && go mod init freightalloc 2>/dev/null || true
go build -o /app/build/freightalloc .
/app/build/freightalloc /app/freight/data /app/output
