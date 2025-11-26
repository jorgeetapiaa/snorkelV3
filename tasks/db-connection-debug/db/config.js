module.exports = {
    user: 'appuser',
    host: 'localhost',
    database: 'testdb',
    password: 'testpass',
    port: 5432,
    max: 10,  // Seems reasonable but will be exhausted due to leaks
    connectionTimeoutMillis: 2000,
    idleTimeoutMillis: 30000
};
