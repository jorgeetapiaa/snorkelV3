package users

import auth.AuthHandler
import auth.Session
import com.sun.net.httpserver.HttpExchange
import http.HttpError
import http.JsonUtil

object UserHandler {
    fun list(ex: HttpExchange, @Suppress("UNUSED_PARAMETER") params: Map<String, String>): Pair<Int, String> {
        val session = AuthHandler.requireSession(ex)
        requireAdmin(session)
        val items = UserStore.list().map(::userToMap)
        return 200 to JsonUtil.encodeObject(mapOf("users" to items))
    }

    fun create(ex: HttpExchange, @Suppress("UNUSED_PARAMETER") params: Map<String, String>): Pair<Int, String> {
        val session = AuthHandler.requireSession(ex)
        requireAdmin(session)
        val body = readBody(ex)
        val obj = try { JsonUtil.parseObject(body) } catch (_: Exception) {
            throw HttpError(400, "{\"error\":\"invalid json\"}")
        }
        val username = (obj["username"] as? String).orEmpty()
        val password = (obj["password"] as? String).orEmpty()
        if (username.isBlank() || password.isBlank()) {
            throw HttpError(400, "{\"error\":\"username and password required\"}")
        }
        if (UserStore.find(username) != null) throw HttpError(409, "{\"error\":\"user exists\"}")
        val role = (obj["role"] as? String) ?: "user"
        if (role !in setOf("user", "admin")) throw HttpError(400, "{\"error\":\"bad role\"}")
        val user = UserStore.create(username, password, (obj["fullName"] as? String).orEmpty(), role)
        return 201 to JsonUtil.encodeObject(userToMap(user))
    }

    fun get(ex: HttpExchange, params: Map<String, String>): Pair<Int, String> {
        val session = AuthHandler.requireSession(ex)
        val id = params["id"]?.toLongOrNull() ?: throw HttpError(400, "{\"error\":\"bad id\"}")
        if (session.role != "admin" && session.userId != id) throw HttpError(403, "{\"error\":\"forbidden\"}")
        val user = UserStore.findById(id) ?: throw HttpError(404, "{\"error\":\"not found\"}")
        return 200 to JsonUtil.encodeObject(userToMap(user))
    }

    fun update(ex: HttpExchange, params: Map<String, String>): Pair<Int, String> {
        val session = AuthHandler.requireSession(ex)
        val id = params["id"]?.toLongOrNull() ?: throw HttpError(400, "{\"error\":\"bad id\"}")
        if (session.role != "admin" && session.userId != id) throw HttpError(403, "{\"error\":\"forbidden\"}")
        val body = readBody(ex)
        val obj = try { JsonUtil.parseObject(body) } catch (_: Exception) {
            throw HttpError(400, "{\"error\":\"invalid json\"}")
        }
        val fullName = obj["fullName"] as? String
        val role = obj["role"] as? String
        if (role != null && session.role != "admin") throw HttpError(403, "{\"error\":\"forbidden\"}")
        if (role != null && role !in setOf("user", "admin")) throw HttpError(400, "{\"error\":\"bad role\"}")
        val updated = UserStore.update(id, fullName, role) ?: throw HttpError(404, "{\"error\":\"not found\"}")
        return 200 to JsonUtil.encodeObject(userToMap(updated))
    }

    fun delete(ex: HttpExchange, params: Map<String, String>): Pair<Int, String> {
        val session = AuthHandler.requireSession(ex)
        requireAdmin(session)
        val id = params["id"]?.toLongOrNull() ?: throw HttpError(400, "{\"error\":\"bad id\"}")
        val ok = UserStore.delete(id)
        if (!ok) throw HttpError(404, "{\"error\":\"not found\"}")
        return 204 to ""
    }

    private fun userToMap(u: User) = mapOf(
        "id" to u.id,
        "username" to u.username,
        "fullName" to u.fullName,
        "role" to u.role,
        "createdAt" to u.createdAt,
        "updatedAt" to u.updatedAt,
    )

    private fun requireAdmin(session: Session) {
        if (session.role != "admin") throw HttpError(403, "{\"error\":\"forbidden\"}")
    }

    private fun readBody(ex: HttpExchange): String = ex.requestBody.readBytes().toString(Charsets.UTF_8)
}
