import auth.AuthHandler
import com.sun.net.httpserver.HttpExchange
import com.sun.net.httpserver.HttpServer
import db.Migrations
import http.HttpError
import http.Route
import http.Router
import users.UserHandler
import java.net.InetSocketAddress

fun main() {
    Migrations.ensureSchema()
    val port = System.getenv("API_PORT")?.toIntOrNull() ?: 8080
    val router = Router(listOf(
        Route("GET", "health") { _, _ -> 200 to "{\"status\":\"ok\"}" },
        Route("POST", "auth/register", AuthHandler::register),
        Route("POST", "auth/login", AuthHandler::login),
        Route("GET", "users", UserHandler::list),
        Route("POST", "users", UserHandler::create),
        Route("GET", "users/:id", UserHandler::get),
        Route("PUT", "users/:id", UserHandler::update),
        Route("DELETE", "users/:id", UserHandler::delete),
    ))

    val server = HttpServer.create(InetSocketAddress(port), 0)
    server.createContext("/") { ex -> dispatch(ex, router) }
    server.executor = null
    server.start()
    println("Listening on :$port")
}

private fun dispatch(ex: HttpExchange, router: Router) {
    var status = 500
    var body = "{\"error\":\"server error\"}"
    try {
        val match = router.find(ex.requestMethod, ex.requestURI.path)
        if (match == null) {
            status = 404; body = "{\"error\":\"not found\"}"
        } else {
            val (route, params) = match
            val (s, b) = route.handler(ex, params)
            status = s; body = b
        }
    } catch (e: HttpError) {
        status = e.status; body = e.body
    } catch (e: Exception) {
        status = 500; body = "{\"error\":\"${e.message?.replace("\"", "'") ?: "server"}\"}"
    }
    respond(ex, status, body)
}

private fun respond(ex: HttpExchange, status: Int, body: String) {
    val bytes = body.toByteArray(Charsets.UTF_8)
    ex.responseHeaders["Content-Type"] = "application/json"
    ex.sendResponseHeaders(status, if (bytes.isEmpty()) -1 else bytes.size.toLong())
    if (bytes.isNotEmpty()) ex.responseBody.use { it.write(bytes) }
}
