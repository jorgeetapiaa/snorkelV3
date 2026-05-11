export class HttpError extends Error {
  constructor(status, message, details = undefined) {
    super(message);
    this.name = "HttpError";
    this.status = status;
    this.details = details;
  }
}

export function badRequest(message, details = undefined) {
  return new HttpError(400, message, details);
}

export function conflict(message = "conflict") {
  return new HttpError(409, message);
}

export function notFound(message = "not found") {
  return new HttpError(404, message);
}

export function methodNotAllowed(message = "method not allowed") {
  return new HttpError(405, message);
}

export function errorBody(error) {
  if (error instanceof HttpError) {
    return {
      error: {
        status: error.status,
        message: error.message,
        details: error.details,
      },
    };
  }
  return {
    error: {
      status: 500,
      message: error instanceof Error ? error.message : String(error),
    },
  };
}
