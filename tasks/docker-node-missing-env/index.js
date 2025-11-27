require('dotenv').config();
const express = require('express');
const app = express();
const port = 3000;

// Validate required configuration
if (!process.env.DATABASE_URL || !process.env.JWT_SECRET || !process.env.API_KEY) {
    // Generic error - agent must investigate to find what's missing
    throw new Error("Application failed to start - check configuration");
}

app.get('/health', (req, res) => {
    res.status(200).json({ status: 'ok', database: process.env.DATABASE_URL });
});

app.listen(port, '0.0.0.0', () => {
    console.log(`App listening on port ${port}`);
});
