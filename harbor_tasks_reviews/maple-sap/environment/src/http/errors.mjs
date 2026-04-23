export class HTTPErrorJSON extends Error {
  constructor(statusCode, message, extra = {}) {
    super(message);
    this.name = "HTTPErrorJSON";
    this.statusCode = statusCode;
    this.extra = extra;
  }
}
