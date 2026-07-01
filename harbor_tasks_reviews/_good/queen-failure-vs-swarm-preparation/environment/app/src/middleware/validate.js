const ApiError = require('../utils/apiError');

function validate(schema, source = 'body') {
  return (req, res, next) => {
    const { error, value } = schema.validate(req[source], {
      abortEarly: false,
      stripUnknown: true,
      convert: true
    });

    if (error) {
      const details = error.details.map((item) => ({
        message: item.message,
        path: item.path.join('.')
      }));
      return next(new ApiError(400, 'Validation failed', details));
    }

    req[source] = value;
    return next();
  };
}

module.exports = validate;
