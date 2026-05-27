package main

import (
	"database/sql"
	"encoding/json"
	"errors"
	"net/http"
	"strconv"
)

type Handlers struct {
	db       *sql.DB
	notarys *NotaryService
	appointments *AppointmentService
}

func (h *Handlers) Health(w http.ResponseWriter, r *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
}

func (h *Handlers) ListNotarys(w http.ResponseWriter, r *http.Request) {
	page, _ := strconv.Atoi(r.URL.Query().Get("page"))
	if page < 1 { page = 1 }
	limit, _ := strconv.Atoi(r.URL.Query().Get("limit"))
	if limit < 1 { limit = 10 }
	doc_category := r.URL.Query().Get("doc_category")
	search := r.URL.Query().Get("search")

	items, err := h.notarys.List(page, limit, doc_category, search)
	if err != nil {
		writeError(w, http.StatusInternalServerError, "Failed to query notaries")
		return
	}
	writeJSON(w, http.StatusOK, map[string]interface{}{
		"notaries": items, "page": page, "limit": limit,
	})
}

func (h *Handlers) GetNotary(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil { writeError(w, http.StatusBadRequest, "Invalid notary ID"); return }
	p, err := h.notarys.GetByID(id)
	if errors.Is(err, ErrNotFound) { writeError(w, http.StatusNotFound, "Notary not found"); return }
	if err != nil { writeError(w, http.StatusInternalServerError, "Failed to query notary"); return }
	writeJSON(w, http.StatusOK, p)
}

func (h *Handlers) CreateNotary(w http.ResponseWriter, r *http.Request) {
	var req CreateNotaryRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "Invalid request body"); return
	}
	if err := validateCreateNotary(req); err != nil { writeError(w, http.StatusBadRequest, err.Error()); return }
	p, err := h.notarys.Create(req)
	if errors.Is(err, ErrDuplicateCommissionNo) {
		writeError(w, http.StatusConflict, "Notary with this commission number already exists"); return
	}
	if err != nil { writeError(w, http.StatusInternalServerError, "Failed to create notary"); return }
	writeJSON(w, http.StatusOK, p)
}

func (h *Handlers) UpdateNotary(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil { writeError(w, http.StatusBadRequest, "Invalid notary ID"); return }
	var req UpdateNotaryRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "Invalid request body"); return
	}
	p, err := h.notarys.Update(id, req)
	if errors.Is(err, ErrNotFound) { writeError(w, http.StatusNotFound, "Notary not found"); return }
	if err != nil { writeError(w, http.StatusInternalServerError, "Failed to update notary"); return }
	writeJSON(w, http.StatusOK, p)
}

func (h *Handlers) DeleteNotary(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil { writeError(w, http.StatusBadRequest, "Invalid notary ID"); return }
	found, err := h.notarys.Delete(id)
	if err != nil { writeError(w, http.StatusInternalServerError, "Failed to delete notary"); return }
	if !found { writeError(w, http.StatusNotFound, "Notary not found"); return }
	writeJSON(w, http.StatusOK, map[string]string{"message": "Notary deleted"})
}

func (h *Handlers) CreateAppointment(w http.ResponseWriter, r *http.Request) {
	var req CreateAppointmentRequest
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		writeError(w, http.StatusBadRequest, "Invalid request body"); return
	}
	if err := validateCreateAppointment(req); err != nil { writeError(w, http.StatusBadRequest, err.Error()); return }
	txn, err := h.appointments.Book(req)
	if errors.Is(err, ErrNotFound) { writeError(w, http.StatusNotFound, "Notary not found"); return }
	if errors.Is(err, ErrNoAvailability) { writeError(w, http.StatusConflict, "Not enough available units"); return }
	if err != nil { writeError(w, http.StatusInternalServerError, "Failed to create appointment"); return }
	writeJSON(w, http.StatusCreated, txn)
}

func (h *Handlers) ListAppointments(w http.ResponseWriter, r *http.Request) {
	items, err := h.appointments.List()
	if err != nil { writeError(w, http.StatusInternalServerError, "Failed to query appointments"); return }
	writeJSON(w, http.StatusOK, map[string]interface{}{"appointments": items})
}

func (h *Handlers) GetAppointment(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil { writeError(w, http.StatusBadRequest, "Invalid appointment ID"); return }

	var txn Appointment
	err = h.db.QueryRow(
		"SELECT id, notary_id, client_name, units, status, due_date, created_at FROM appointments WHERE id = ?", id,
	).Scan(&txn.ID, &txn.NotaryID, &txn.ClientName, &txn.Units, &txn.Status, &txn.DueDate, &txn.CreatedAt)
	if err == sql.ErrNoRows { writeError(w, http.StatusNotFound, "Appointment not found"); return }
	if err != nil { writeError(w, http.StatusInternalServerError, "Failed to query appointment"); return }
	writeJSON(w, http.StatusOK, txn)
}

func (h *Handlers) ReturnAppointment(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil { writeError(w, http.StatusBadRequest, "Invalid appointment ID"); return }
	txn, err := h.appointments.Return(id)
	if errors.Is(err, ErrNotFound) { writeError(w, http.StatusNotFound, "Appointment not found"); return }
	if errors.Is(err, ErrAlreadyReturned) { writeError(w, http.StatusConflict, "Appointment already returned"); return }
	if err != nil { writeError(w, http.StatusInternalServerError, "Failed to return appointment"); return }
	writeJSON(w, http.StatusOK, txn)
}
