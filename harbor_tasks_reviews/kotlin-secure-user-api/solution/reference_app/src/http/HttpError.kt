package http

class HttpError(val status: Int, val body: String) : RuntimeException(body)
