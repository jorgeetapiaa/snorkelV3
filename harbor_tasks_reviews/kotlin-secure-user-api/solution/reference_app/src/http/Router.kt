package http

import com.sun.net.httpserver.HttpExchange

typealias Handler = (HttpExchange, Map<String, String>) -> Pair<Int, String>

data class Route(val method: String, val pattern: String, val handler: Handler) {
    private val parts = pattern.trim('/').split('/')

    fun match(method: String, path: String): Map<String, String>? {
        if (this.method != method) return null
        val pathParts = path.trim('/').split('/')
        if (pathParts.size != parts.size) return null
        val params = mutableMapOf<String, String>()
        for (i in parts.indices) {
            val p = parts[i]
            if (p.startsWith(":")) params[p.substring(1)] = pathParts[i]
            else if (p != pathParts[i]) return null
        }
        return params
    }
}

class Router(private val routes: List<Route>) {
    fun find(method: String, path: String): Pair<Route, Map<String, String>>? {
        for (r in routes) {
            val m = r.match(method, path)
            if (m != null) return r to m
        }
        return null
    }
}
