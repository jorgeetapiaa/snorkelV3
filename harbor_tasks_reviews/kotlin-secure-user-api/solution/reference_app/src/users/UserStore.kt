package users

import auth.Passwords
import db.Db
import java.sql.ResultSet
import java.time.Instant

object UserStore {
    fun create(username: String, password: String, fullName: String = "", role: String = "user"): User {
        val salt = Passwords.randomSalt()
        val hash = Passwords.hash(password, salt)
        val now = Instant.now().toString()
        Db.connect().use { c ->
            c.prepareStatement(
                "INSERT INTO users (username, full_name, role, salt, password_hash, created_at, updated_at) " +
                    "VALUES (?, ?, ?, ?, ?, ?, ?)"
            ).use { ps ->
                ps.setString(1, username)
                ps.setString(2, fullName)
                ps.setString(3, role)
                ps.setString(4, salt)
                ps.setString(5, hash)
                ps.setString(6, now)
                ps.setString(7, now)
                ps.executeUpdate()
            }
        }
        return find(username) ?: error("user missing after insert")
    }

    fun find(username: String): User? {
        Db.connect().use { c ->
            c.prepareStatement("SELECT * FROM users WHERE username = ?").use { ps ->
                ps.setString(1, username)
                ps.executeQuery().use { rs -> return if (rs.next()) mapUser(rs) else null }
            }
        }
    }

    fun findById(id: Long): User? {
        Db.connect().use { c ->
            c.prepareStatement("SELECT * FROM users WHERE id = ?").use { ps ->
                ps.setLong(1, id)
                ps.executeQuery().use { rs -> return if (rs.next()) mapUser(rs) else null }
            }
        }
    }

    fun credentials(username: String): Triple<Long, String, String>? {
        Db.connect().use { c ->
            c.prepareStatement("SELECT id, salt, password_hash FROM users WHERE username = ?").use { ps ->
                ps.setString(1, username)
                ps.executeQuery().use { rs ->
                    return if (rs.next()) Triple(rs.getLong(1), rs.getString(2), rs.getString(3)) else null
                }
            }
        }
    }

    fun list(): List<User> {
        val out = mutableListOf<User>()
        Db.connect().use { c ->
            c.createStatement().use { st ->
                st.executeQuery("SELECT * FROM users ORDER BY id").use { rs ->
                    while (rs.next()) out.add(mapUser(rs))
                }
            }
        }
        return out
    }

    fun update(id: Long, fullName: String?, role: String?): User? {
        val current = findById(id) ?: return null
        val newFull = fullName ?: current.fullName
        val newRole = role ?: current.role
        val now = Instant.now().toString()
        Db.connect().use { c ->
            c.prepareStatement("UPDATE users SET full_name = ?, role = ?, updated_at = ? WHERE id = ?").use { ps ->
                ps.setString(1, newFull)
                ps.setString(2, newRole)
                ps.setString(3, now)
                ps.setLong(4, id)
                ps.executeUpdate()
            }
        }
        return findById(id)
    }

    fun delete(id: Long): Boolean {
        Db.connect().use { c ->
            c.prepareStatement("DELETE FROM users WHERE id = ?").use { ps ->
                ps.setLong(1, id)
                return ps.executeUpdate() > 0
            }
        }
    }

    private fun mapUser(rs: ResultSet) = User(
        id = rs.getLong("id"),
        username = rs.getString("username"),
        fullName = rs.getString("full_name") ?: "",
        role = rs.getString("role"),
        createdAt = rs.getString("created_at"),
        updatedAt = rs.getString("updated_at"),
    )
}
