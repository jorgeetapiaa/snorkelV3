export class HttpError extends Error {
  constructor(statusCode, message, details = null) {
    super(message);
    this.name = "HttpError";
    this.statusCode = Number(statusCode);
    this.details = details;
  }
}

export function asErrorPayload(error) {
  if (error instanceof HttpError) {
    return {
      statusCode: error.statusCode,
      body: {
        error: error.message,
      },
    };
  }
  return {
    statusCode: 500,
    body: {
      error: "internal_server_error",
    },
  };
}
