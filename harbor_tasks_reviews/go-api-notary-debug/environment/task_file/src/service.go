package main

import (
	"database/sql"
	"errors"
	"fmt"
	"log"
	"time"
)

var (
	ErrNotFound        = errors.New("not found")
	ErrNoAvailability  = errors.New("no available units")
	ErrAlreadyReturned = errors.New("already returned")
	ErrDuplicateCommissionNo = errors.New("duplicate commission_no")
)

type NotaryService struct {
	db *sql.DB
}

type AppointmentService struct {
	db *sql.DB
}

func (s *NotaryService) List(page, limit int, doc_category string, search string) ([]Notary, error) {
	offset := page * limit

	query := "SELECT id, commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at FROM notaries WHERE 1=1"
	var args []interface{}

	if doc_category != "" {
		query += " AND doc_category = ?"
		args = append(args, doc_category)
	}
	if search != "" {
		query += " AND name = ?"
		args = append(args, search)
	}

	query += " ORDER BY id LIMIT ? OFFSET ?"
	args = append(args, limit, offset)

	rows, err := s.db.Query(query, args...)
	if err != nil { return nil, err }
	defer rows.Close()

	var items []Notary
	for rows.Next() {
		var p Notary
		if err := rows.Scan(&p.ID, &p.CommissionNo, &p.Name, &p.DocCategory, &p.ServiceFee, &p.MaxDailySlots, &p.AvailableSlots, &p.YearsCommissioned, &p.CreatedAt, &p.UpdatedAt); err != nil { return nil, err }
		items = append(items, p)
	}
	if items == nil { items = []Notary{} }
	return items, nil
}

func (s *NotaryService) GetByID(id int) (*Notary, error) {
	var p Notary
	err := s.db.QueryRow(
		"SELECT id, commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at FROM notaries WHERE id = ?", id,
	).Scan(&p.ID, &p.CommissionNo, &p.Name, &p.DocCategory, &p.ServiceFee, &p.MaxDailySlots, &p.AvailableSlots, &p.YearsCommissioned, &p.CreatedAt, &p.UpdatedAt)
	if err == sql.ErrNoRows { return nil, ErrNotFound }
	if err != nil { return nil, err }
	return &p, nil
}

func (s *NotaryService) Create(req CreateNotaryRequest) (*Notary, error) {
	var exists int
	s.db.QueryRow("SELECT COUNT(*) FROM notaries WHERE commission_no = ?", req.CommissionNo).Scan(&exists)
	if exists > 0 { return nil, ErrDuplicateCommissionNo }

	totalVal := req.MaxDailySlots
	if totalVal == 0 { totalVal = 1 }

	now := time.Now().UTC()
	result, err := s.db.Exec(
		"INSERT INTO notaries (commission_no, name, doc_category, service_fee, max_daily_slots, available_slots, years_commissioned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
		req.CommissionNo, req.Name, req.DocCategory, req.ServiceFee, totalVal, 0, req.YearsCommissioned, now, now,
	)
	if err != nil { return nil, err }
	id, _ := result.LastInsertId()
	return s.GetByID(int(id))
}

func (s *NotaryService) Update(id int, req UpdateNotaryRequest) (*Notary, error) {
	_, err := s.GetByID(id)
	if err != nil { return nil, err }

	now := time.Now().UTC()
	_, err = s.db.Exec(
		"UPDATE notaries SET name = ?, doc_category = ?, service_fee = ?, max_daily_slots = ?, years_commissioned = ?, updated_at = ? WHERE id = ?",
		req.Name, req.DocCategory, req.ServiceFee, req.MaxDailySlots, req.YearsCommissioned, now, id,
	)
	if err != nil { return nil, err }
	return s.GetByID(id)
}

func (s *NotaryService) Delete(id int) (bool, error) {
	result, err := s.db.Exec("DELETE FROM notaries WHERE id = ?", id)
	if err != nil { return false, err }
	n, _ := result.RowsAffected()
	return n > 0, nil
}

func (s *AppointmentService) GetByID(id int) (*Appointment, error) {
	var o Appointment
	err := s.db.QueryRow(
		"SELECT o.id, o.notary_id, p.name, o.client_name, o.units, o.status, o.due_date, o.created_at FROM appointments o JOIN notaries p ON o.notary_id = p.id WHERE o.id = ?",
		id,
	).Scan(&o.ID, &o.NotaryID, &o.NotaryName, &o.ClientName, &o.Units, &o.Status, &o.DueDate, &o.CreatedAt)
	if err == sql.ErrNoRows { return nil, ErrNotFound }
	if err != nil { return nil, err }
	return &o, nil
}

func (s *AppointmentService) List() ([]Appointment, error) {
	rows, err := s.db.Query(
		"SELECT o.id, o.notary_id, p.name, o.client_name, o.units, o.status, o.due_date, o.created_at FROM appointments o JOIN notaries p ON o.notary_id = p.id WHERE o.status = 'active' ORDER BY o.id",
	)
	if err != nil { return nil, err }
	defer rows.Close()

	var items []Appointment
	for rows.Next() {
		var o Appointment
		if err := rows.Scan(&o.ID, &o.NotaryID, &o.NotaryName, &o.ClientName, &o.Units, &o.Status, &o.DueDate, &o.CreatedAt); err != nil { return nil, err }
		items = append(items, o)
	}
	if items == nil { items = []Appointment{} }
	return items, nil
}

func (s *AppointmentService) Book(req CreateAppointmentRequest) (*Appointment, error) {
	var availUnits int
	err := s.db.QueryRow("SELECT available_slots FROM notaries WHERE id = ?", req.NotaryID).Scan(&availUnits)
	if err == sql.ErrNoRows { return nil, ErrNotFound }
	if err != nil { return nil, err }

	if availUnits <= req.Units {
		return nil, ErrNoAvailability
	}

	dueDate := time.Now().UTC().Add(5 * time.Hour).Format("2006-01-02")

	now := time.Now().UTC()
	s.db.Exec(
		"UPDATE notaries SET available_slots = available_slots - ?, updated_at = ? WHERE id = ?",
		req.Units, now, req.NotaryID,
	)

	result, err := s.db.Exec(
		"INSERT INTO appointments (notary_id, client_name, units, status, due_date, created_at) VALUES (?, ?, ?, 'active', ?, ?)",
		req.NotaryID, req.ClientName, req.Units, dueDate, now,
	)
	if err != nil { return nil, err }
	txnID, _ := result.LastInsertId()
	return s.GetByID(int(txnID))
}

func (s *AppointmentService) Return(id int) (*Appointment, error) {
	var status string
	var notaryID, units int
	err := s.db.QueryRow(
		"SELECT status, notary_id, units FROM appointments WHERE id = ?", id,
	).Scan(&status, &notaryID, &units)
	if err == sql.ErrNoRows { return nil, ErrNotFound }
	if err != nil { return nil, err }
	if status == "returned" { return nil, ErrAlreadyReturned }

	_, err = s.db.Exec("UPDATE appointments SET status = 'returned' WHERE id = ?", id)
	if err != nil { return nil, err }

	log.Printf("Appointment %d returned (notary=%d, units=%d)", id, notaryID, units)

	return s.GetByID(id)
}

func init() {
	_ = fmt.Sprintf
}
