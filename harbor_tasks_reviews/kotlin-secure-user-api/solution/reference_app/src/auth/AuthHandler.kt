package auth

import com.sun.net.httpserver.HttpExchange
import http.HttpError
import http.JsonUtil
import users.UserStore

object AuthHandler {
    fun register(ex: HttpExchange, @Suppress("UNUSED_PARAMETER") params: Map<String, String>): Pair<Int, String> {
        val body = readBody(ex)
        val obj = try { JsonUtil.parseObject(body) } catch (_: Exception) {
            throw HttpError(400, "{\"error\":\"invalid json\"}")
        }
        val username = (obj["username"] as? String).orEmpty()
        val password = (obj["password"] as? String).orEmpty()
        if (username.isBlank() || password.isBlank()) {
            throw HttpError(400, "{\"error\":\"username and password required\"}")
        }
        if (UserStore.find(username) != null) {
            throw HttpError(409, "{\"error\":\"user exists\"}")
        }
        val u = UserStore.create(username, password, fullName = (obj["fullName"] as? String).orEmpty(), role = "user")
        return 201 to JsonUtil.encodeObject(mapOf(
            "id" to u.id,
            "username" to u.username,
            "role" to u.role,
            "fullName" to u.fullName,
            "createdAt" to u.createdAt,
            "updatedAt" to u.updatedAt,
        ))
    }

    fun login(ex: HttpExchange, @Suppress("UNUSED_PARAMETER") params: Map<String, String>): Pair<Int, String> {
        val body = readBody(ex)
        val obj = try { JsonUtil.parseObject(body) } catch (_: Exception) {
            throw HttpError(400, "{\"error\":\"invalid json\"}")
        }
        val username = (obj["username"] as? String).orEmpty()
        val password = (obj["password"] as? String).orEmpty()
        val creds = UserStore.credentials(username)
            ?: throw HttpError(401, "{\"error\":\"invalid credentials\"}")
        val (id, salt, hash) = creds
        if (!Passwords.verify(password, salt, hash)) throw HttpError(401, "{\"error\":\"invalid credentials\"}")
        val token = Tokens.issue(id)
        return 200 to JsonUtil.encodeObject(mapOf("token" to token))
    }

    fun requireSession(ex: HttpExchange): Session {
        val header = ex.requestHeaders.getFirst("Authorization")
            ?: throw HttpError(401, "{\"error\":\"missing token\"}")
        if (!header.startsWith("Bearer ")) throw HttpError(401, "{\"error\":\"bad auth scheme\"}")
        val token = header.removePrefix("Bearer ").trim()
        val userId = Tokens.resolve(token) ?: throw HttpError(401, "{\"error\":\"invalid token\"}")
        val user = UserStore.findById(userId) ?: throw HttpError(401, "{\"error\":\"invalid token\"}")
        return Session(user.id, user.role)
    }

    private fun readBody(ex: HttpExchange): String = ex.requestBody.readBytes().toString(Charsets.UTF_8)
}
