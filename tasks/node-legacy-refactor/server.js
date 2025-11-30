const express = require('express');
const sqlite3 = require('sqlite3').verbose();

const app = express();
const port = 3000;
const db = new sqlite3.Database(':memory:');

app.use(express.json());

// Initialize DB
db.serialize(() => {
  db.run('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, role TEXT)');
  db.run('CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, item TEXT, amount REAL)');
  db.run("INSERT INTO users (name, email, role) VALUES ('Alice', 'alice@example.com', 'admin')");
  db.run("INSERT INTO users (name, email, role) VALUES ('Bob', 'bob@example.com', 'user')");
});

// Get all users
app.get('/users', (req, res) => {
  db.all('SELECT * FROM users', (err, rows) => {
    if (err) {
      return res.status(500).json({ error: err.message });
    }
    return res.json(rows);
  });
});

// Get user by ID with orders
app.get('/users/:id', (req, res) => {
  const userId = req.params.id;
  db.get('SELECT * FROM users WHERE id = ?', [userId], (err, user) => {
    if (err) {
      return res.status(500).json({ error: err.message });
    }
    if (!user) {
      return res.status(404).json({ error: 'User not found' });
    }
    db.all('SELECT * FROM orders WHERE user_id = ?', [userId], (err2, orders) => {
      if (err2) {
        return res.status(500).json({ error: err2.message });
      }
      return res.json({ ...user, orders });
    });
  });
});

// Create order
app.post('/users/:id/orders', (req, res) => {
  const userId = req.params.id;
  const { item, amount } = req.body;

  if (!item || !amount) {
    return res.status(400).json({ error: 'Missing item or amount' });
  }
  if (amount < 0) {
    return res.status(400).json({ error: 'Amount cannot be negative' });
  }

  db.get('SELECT * FROM users WHERE id = ?', [userId], (err, user) => {
    if (err) {
      return res.status(500).json({ error: err.message });
    }
    if (!user) {
      return res.status(404).json({ error: 'User not found' });
    }

    db.run(
      'INSERT INTO orders (user_id, item, amount) VALUES (?, ?, ?)',
      [userId, item, amount],
      function (err2) {
        if (err2) {
          return res.status(500).json({ error: err2.message });
        }
        return res.status(201).json({
          id: this.lastID,
          user_id: userId,
          item,
          amount,
        });
      }
    );
  });
});

// Update user
app.put('/users/:id', (req, res) => {
  const userId = req.params.id;
  const { name, email } = req.body;

  db.run(
    'UPDATE users SET name = ?, email = ? WHERE id = ?',
    [name, email, userId],
    function (err) {
      if (err) {
        return res.status(500).json({ error: err.message });
      }
      if (this.changes === 0) {
        return res.status(404).json({ error: 'User not found' });
      }
      return res.json({ message: 'User updated' });
    }
  );
});

if (require.main === module) {
  app.listen(port, () => {
    console.log(`Legacy app listening on port ${port}`);
  });
}

module.exports = app;
