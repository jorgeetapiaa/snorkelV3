package main

import (
	"log"
	"net/http"
)

var store *Store

func main() {
	store = NewStore()

	mux := http.NewServeMux()

	// Register the exact low-stock path before the /products/ prefix handler
	// to prevent the prefix handler from capturing it.
	mux.HandleFunc("/products/low-stock", handleLowStock)
	// /products/{id}, /products/{id}/restock, /products/{id}/cost-basis
	mux.HandleFunc("/products/", handleProductRoutes)
	mux.HandleFunc("/products", handleProducts)

	// /customers/{id}, /customers/{id}/credit
	mux.HandleFunc("/customers/", handleCustomerRoutes)
	mux.HandleFunc("/customers", handleCustomers)

	// /orders/{id}/{action}
	mux.HandleFunc("/orders/", handleOrderAction)
	mux.HandleFunc("/orders", handleOrders)

	log.Println("Stock Ledger API listening on :8080")
	log.Fatal(http.ListenAndServe(":8080", mux))
}
