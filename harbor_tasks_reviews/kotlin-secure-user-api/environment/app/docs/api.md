API routes

- POST /auth/register {username, password}
- POST /auth/login {username, password}
- GET /users (auth, admin)
- POST /users {username, password, fullName, role} (auth, admin)
- GET /users/:id (auth, self or admin)
- PUT /users/:id {fullName?, role?} (auth, self or admin)
- DELETE /users/:id (auth, admin)
- GET /metrics (auth, admin)
- GET /health (public)
