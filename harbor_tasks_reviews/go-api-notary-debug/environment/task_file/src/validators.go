package main

import "errors"

func validateCreateNotary(req CreateNotaryRequest) error {
	if req.Name == "" || req.DocCategory == "" || req.CommissionNo == "" {
		return errors.New("name, doc_category, and commission_no are required")
	}
	if req.ServiceFee <= 0 {
		return errors.New("service_fee must be positive")
	}
	return nil
}

func validateCreateAppointment(req CreateAppointmentRequest) error {
	if req.NotaryID == 0 || req.Units <= 0 || req.ClientName == "" {
		return errors.New("notary_id, units, and client_name are required")
	}
	return nil
}
