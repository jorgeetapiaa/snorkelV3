package metrics

import auth.AuthHandler
import com.sun.net.httpserver.HttpExchange
import http.HttpError
import http.JsonUtil

object MetricsHandler {
    fun get(ex: HttpExchange, @Suppress("UNUSED_PARAMETER") params: Map<String, String>): Pair<Int, String> {
        val session = AuthHandler.requireSession(ex)
        if (session.role != "admin") throw HttpError(403, "{\"error\":\"forbidden\"}")
        return 200 to JsonUtil.encodeObject(Metrics.snapshot())
    }
}
