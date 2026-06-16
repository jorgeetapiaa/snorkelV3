The booking service at /app is a TypeScript/Express/Prisma application that manages seat reservations for events. Customers create bookings via POST /api/bookings and cancel them via DELETE /api/bookings/:id.

Only bookings in `confirmed` status may be cancelled. Attempting to cancel a booking in any other status — including `pending`, `cancellation_requested`, or `cancelled` — must be rejected with HTTP 400 or higher.
