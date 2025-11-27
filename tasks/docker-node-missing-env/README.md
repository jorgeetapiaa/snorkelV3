# Node.js Express App

A simple Express application that requires environment configuration.

## Running Locally

```bash
npm install
npm start
```

## Running with Docker Compose

For convenience, you can use docker-compose to run the application:

```bash
docker-compose up
```

The app will be available at http://localhost:3000

## Environment Variables

The application requires the following environment variables to be set:
- `DATABASE_URL` - Database connection string
- `JWT_SECRET` - Secret key for JWT tokens

These are configured in the `.env` file.
