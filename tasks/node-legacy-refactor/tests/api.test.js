const request = require('supertest');
const app = require('../server');

describe('User API', () => {
  let server;

  beforeAll((done) => {
    // Wait for DB initialization if needed, though in-memory is fast.
    // In a real app we might need a ready signal.
    // For this simple task, we just wait a tiny bit or rely on the event loop.
    done();
  });

  describe('GET /users', () => {
    it('should return all users', async () => {
      const res = await request(app).get('/users');
      expect(res.statusCode).toEqual(200);
      expect(res.body.length).toBeGreaterThan(0);
      expect(res.body[0]).toHaveProperty('email');
    });
  });

  describe('GET /users/:id', () => {
    it('should return a user with orders', async () => {
      const res = await request(app).get('/users/1');
      expect(res.statusCode).toEqual(200);
      expect(res.body).toHaveProperty('name', 'Alice');
      expect(res.body).toHaveProperty('orders');
      expect(Array.isArray(res.body.orders)).toBe(true);
    });

    it('should return 404 for non-existent user', async () => {
      const res = await request(app).get('/users/999');
      expect(res.statusCode).toEqual(404);
    });
  });

  describe('POST /users/:id/orders', () => {
    it('should create a new order', async () => {
      const res = await request(app)
        .post('/users/1/orders')
        .send({ item: 'Laptop', amount: 1200.50 });

      expect(res.statusCode).toEqual(201);
      expect(res.body).toHaveProperty('id');
      expect(res.body).toHaveProperty('item', 'Laptop');
    });

    it('should validate input', async () => {
      const res = await request(app)
        .post('/users/1/orders')
        .send({ item: 'Laptop' }); // Missing amount

      expect(res.statusCode).toEqual(400);
    });

    it('should prevent negative amounts', async () => {
      const res = await request(app)
        .post('/users/1/orders')
        .send({ item: 'Laptop', amount: -10 });

      expect(res.statusCode).toEqual(400);
    });
  });

  describe('PUT /users/:id', () => {
    it('should update user profile', async () => {
      const res = await request(app)
        .put('/users/2')
        .send({ name: 'Bobby', email: 'bobby@example.com' });

      expect(res.statusCode).toEqual(200);

      // Verify update
      const check = await request(app).get('/users/2');
      expect(check.body.name).toEqual('Bobby');
    });
  });
});
