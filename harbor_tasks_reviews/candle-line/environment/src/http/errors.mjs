export class HttpError extends Error {
  constructor(statusCode, message) {
    super(message);
    this.name = "HttpError";
    this.statusCode = statusCode;
  }
}

export function asHttpError(error) {
  if (error instanceof HttpError) return error;
  return new HttpError(500, error instanceof Error ? error.message : "internal server error");
}
