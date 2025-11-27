SELECT * FROM users WHERE email = 'test@example.com';

SELECT u.name, o.total_price FROM users u JOIN orders o ON u.id = o.user_id WHERE o.created_at > '2024-01-01';

SELECT * FROM users, orders WHERE users.id = 1;

SELECT * FROM users WHERE id IN (SELECT user_id FROM orders WHERE total_price > 100);

SELECT * FROM users WHERE age > 18 AND email LIKE '%@gmail.com';

SELECT id, name FROM users WHERE id = 123;

SELECT * FROM orders WHERE user_id = 5 AND created_at > '2024-01-01';

SELECT * FROM products WHERE category = 'electronics';
