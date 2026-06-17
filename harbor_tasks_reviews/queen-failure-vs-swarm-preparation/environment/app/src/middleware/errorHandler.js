function errorHandler(err, req, res, next) {
  const statusCode = err.statusCode || 500;
  const payload = {
    error: {
      message: err.message || 'Internal server error'
    }
  };

  if (err.details) {
    payload.error.details = err.details;
  }

  if (process.env.NODE_ENV !== 'production') {
    payload.error.stack = err.stack;
  }

  res.status(statusCode).json(payload);
}

module.exports = errorHandler;
