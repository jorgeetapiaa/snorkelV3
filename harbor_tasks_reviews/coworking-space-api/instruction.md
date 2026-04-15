There's a Node.js Express application running on port 3000 that manages a coworking space — members, spaces, and bookings. The codebase has several bugs that need fixing.

The buggy files are /app/calculator.js, /app/database.js, and /app/handlers.js. Don't touch server.js, app.js, config.js, models.js, middleware.js, schema.sql, or seed.sql.

A few things that should work but don't: creating resources should return 201 not 200, the available spaces filter should exclude spaces where available is 0, booking an unavailable space should return 409, pagination uses 1-indexed pages, the members list should return all members regardless of their active status, deleting a member who has bookings should return 409, and cancelling an already-cancelled booking should return 409.

Booking slot conflict detection is broken — it currently blocks valid bookings and lets double-bookings through. A member's bookings endpoint returns everyone's bookings instead of just that member's.

The booking cost should be hours × hourly_rate with no markup. Hours are counted as end_hour minus start_hour (e.g., hours 9 to 12 is 3 hours). The loyalty discount for members with 5 or more total bookings is 10%, not 5%. The revenue report should sum booking costs, not count bookings.
