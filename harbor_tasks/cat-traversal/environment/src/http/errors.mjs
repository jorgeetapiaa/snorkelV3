export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export function errorBody(error) {
  if (error instanceof HttpError) {
    return { error: error.message, status: error.status };
  }
  return { error: error instanceof Error ? error.message : "internal server error", status: 500 };
}

export function methodNotAllowed(message = "method not allowed") {
  return new HttpError(405, message);
}

export function notFound(message = "not found") {
  return new HttpError(404, message);
}

export function conflict(message = "conflict") {
  return new HttpError(409, message);
}

export function badRequest(message = "bad request") {
  return new HttpError(400, message);
}
