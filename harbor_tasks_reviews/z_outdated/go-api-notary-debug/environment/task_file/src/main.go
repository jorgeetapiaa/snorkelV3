package main

import (
	"log"
	"net/http"
)

func main() {
	db := initDB()
	defer db.Close()
	seedDB(db)

	ps := &NotaryService{db: db}
	os := &AppointmentService{db: db}
	h := &Handlers{db: db, notarys: ps, appointments: os}

	mux := http.NewServeMux()
	mux.HandleFunc("GET /api/health", h.Health)
	mux.HandleFunc("GET /api/notaries", h.ListNotarys)
	mux.HandleFunc("GET /api/notaries/{id}", h.GetNotary)
	mux.HandleFunc("POST /api/notaries", h.CreateNotary)
	mux.HandleFunc("PUT /api/notaries/{id}", h.UpdateNotary)
	mux.HandleFunc("DELETE /api/notaries/{id}", h.DeleteNotary)
	mux.HandleFunc("POST /api/appointments", h.CreateAppointment)
	mux.HandleFunc("GET /api/appointments", h.ListAppointments)
	mux.HandleFunc("GET /api/appointments/{id}", h.GetAppointment)
	mux.HandleFunc("PATCH /api/appointments/{id}/return", h.ReturnAppointment)

	log.Println("Server starting on :8080")
	log.Fatal(http.ListenAndServe(":8080", loggingMiddleware(mux)))
}
