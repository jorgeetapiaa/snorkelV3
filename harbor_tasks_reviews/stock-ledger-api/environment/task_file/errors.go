package main

// NotFoundError is returned when a requested resource does not exist.
type NotFoundError struct{ msg string }

func (e *NotFoundError) Error() string { return e.msg }

// ConflictError is returned when an operation violates a state constraint.
type ConflictError struct{ msg string }

func (e *ConflictError) Error() string { return e.msg }

// ValidationError is returned when request input fails validation.
type ValidationError struct{ msg string }

func (e *ValidationError) Error() string { return e.msg }
