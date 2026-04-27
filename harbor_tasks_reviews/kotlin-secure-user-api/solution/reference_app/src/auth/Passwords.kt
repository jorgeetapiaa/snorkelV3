package auth

import java.security.SecureRandom
import java.util.Base64
import javax.crypto.SecretKeyFactory
import javax.crypto.spec.PBEKeySpec

object Passwords {
    private const val ITERATIONS = 120_000
    private const val KEY_BITS = 256

    fun randomSalt(): String {
        val bytes = ByteArray(16).also { SecureRandom().nextBytes(it) }
        return Base64.getEncoder().encodeToString(bytes)
    }

    fun hash(password: String, saltB64: String): String {
        val salt = Base64.getDecoder().decode(saltB64)
        val spec = PBEKeySpec(password.toCharArray(), salt, ITERATIONS, KEY_BITS)
        val f = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
        val key = f.generateSecret(spec).encoded
        return Base64.getEncoder().encodeToString(key)
    }

    fun verify(password: String, saltB64: String, expectedHashB64: String): Boolean {
        val got = hash(password, saltB64).toByteArray()
        val exp = expectedHashB64.toByteArray()
        if (got.size != exp.size) return false
        var diff = 0
        for (i in got.indices) diff = diff or (got[i].toInt() xor exp[i].toInt())
        return diff == 0
    }
}
