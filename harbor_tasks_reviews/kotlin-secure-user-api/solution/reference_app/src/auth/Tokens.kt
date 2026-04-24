package auth

import db.Db
import java.security.SecureRandom
import java.time.Instant
import java.time.temporal.ChronoUnit

object Tokens {
    fun issue(userId: Long, ttlHours: Long = 24): String {
        val token = randomHex(32)
        val expires = Instant.now().plus(ttlHours, ChronoUnit.HOURS).toString()
        Db.connect().use { c ->
            c.prepareStatement("INSERT INTO tokens (token, user_id, expires_at) VALUES (?, ?, ?)").use { ps ->
                ps.setString(1, token)
                ps.setLong(2, userId)
                ps.setString(3, expires)
                ps.executeUpdate()
            }
        }
        return token
    }

    /** Returns the user id if the token is valid and unexpired. */
    fun resolve(token: String): Long? {
        Db.connect().use { c ->
            c.prepareStatement("SELECT user_id, expires_at FROM tokens WHERE token = ?").use { ps ->
                ps.setString(1, token)
                ps.executeQuery().use { rs ->
                    if (!rs.next()) return null
                    val userId = rs.getLong(1)
                    val expires = Instant.parse(rs.getString(2))
                    return if (Instant.now().isBefore(expires)) userId else null
                }
            }
        }
    }

    fun revoke(token: String) {
        Db.connect().use { c ->
            c.prepareStatement("DELETE FROM tokens WHERE token = ?").use { ps ->
                ps.setString(1, token)
                ps.executeUpdate()
            }
        }
    }

    private fun randomHex(bytes: Int): String {
        val b = ByteArray(bytes).also { SecureRandom().nextBytes(it) }
        return b.joinToString("") { "%02x".format(it) }
    }
}
