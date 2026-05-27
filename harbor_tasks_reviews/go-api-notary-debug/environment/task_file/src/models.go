package main

import "time"

type Notary struct {
	ID            int       `json:"id"`
	CommissionNo string    `json:"commission_no"`
	Name          string    `json:"name"`
	DocCategory string    `json:"doc_category"`
	ServiceFee float64   `json:"service_fee"`
	MaxDailySlots int       `json:"max_daily_slots"`
	AvailableSlots int       `json:"availableSlots"`
	YearsCommissioned int       `json:"years_commissioned"`
	CreatedAt     time.Time `json:"created_at"`
	UpdatedAt     time.Time `json:"updated_at"`
}

type Appointment struct {
	ID            int       `json:"id"`
	NotaryID int       `json:"notary_id"`
	NotaryName string    `json:"notary_name"`
	ClientName string    `json:"client_name"`
	Units        int       `json:"units"`
	Status       string    `json:"status"`
	DueDate      string    `json:"due_date"`
	CreatedAt    time.Time `json:"created_at"`
}

type CreateNotaryRequest struct {
	CommissionNo string  `json:"commission_no"`
	Name          string  `json:"name"`
	DocCategory string  `json:"doc_category"`
	ServiceFee float64 `json:"service_fee"`
	MaxDailySlots int     `json:"max_daily_slots"`
	YearsCommissioned int     `json:"years_commissioned"`
}

type UpdateNotaryRequest struct {
	Name          string  `json:"name"`
	DocCategory string  `json:"doc_category"`
	ServiceFee float64 `json:"service_fee"`
	MaxDailySlots int     `json:"max_daily_slots"`
	YearsCommissioned int     `json:"years_commissioned"`
}

type CreateAppointmentRequest struct {
	NotaryID int    `json:"notary_id"`
	ClientName string `json:"client_name"`
	Units     int    `json:"units"`
}
