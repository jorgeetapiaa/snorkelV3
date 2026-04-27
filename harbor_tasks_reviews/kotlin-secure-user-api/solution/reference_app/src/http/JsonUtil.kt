package http

/** Minimal JSON reader/writer sufficient for flat string/number/boolean objects and string arrays. */
object JsonUtil {
    fun parseObject(s: String): Map<String, Any?> {
        val p = Parser(s.trim())
        p.skipWs()
        if (p.peek() != '{') throw IllegalArgumentException("expected object")
        return p.readObject()
    }

    fun encodeObject(m: Map<String, Any?>): String {
        val sb = StringBuilder("{")
        var first = true
        for ((k, v) in m) {
            if (!first) sb.append(",")
            first = false
            sb.append("\"").append(esc(k)).append("\":").append(encodeValue(v))
        }
        sb.append("}")
        return sb.toString()
    }

    fun encodeArray(items: List<Any?>): String =
        items.joinToString(",", "[", "]") { encodeValue(it) }

    private fun encodeValue(v: Any?): String = when (v) {
        null -> "null"
        is Boolean -> v.toString()
        is Number -> v.toString()
        is Map<*, *> -> encodeObject(@Suppress("UNCHECKED_CAST") (v as Map<String, Any?>))
        is List<*> -> encodeArray(v)
        else -> "\"${esc(v.toString())}\""
    }

    private fun esc(s: String): String {
        val sb = StringBuilder()
        for (c in s) {
            when (c) {
                '\\' -> sb.append("\\\\")
                '"' -> sb.append("\\\"")
                '\n' -> sb.append("\\n")
                '\r' -> sb.append("\\r")
                '\t' -> sb.append("\\t")
                else -> if (c.code < 0x20) sb.append("\\u%04x".format(c.code)) else sb.append(c)
            }
        }
        return sb.toString()
    }

    private class Parser(private val s: String) {
        private var i = 0
        fun peek(): Char = s[i]
        fun skipWs() { while (i < s.length && s[i].isWhitespace()) i++ }

        fun readObject(): Map<String, Any?> {
            val out = LinkedHashMap<String, Any?>()
            expect('{')
            skipWs()
            if (peek() == '}') { i++; return out }
            while (true) {
                skipWs()
                val key = readString()
                skipWs()
                expect(':')
                skipWs()
                out[key] = readValue()
                skipWs()
                if (peek() == ',') { i++; continue }
                if (peek() == '}') { i++; return out }
                throw IllegalArgumentException("expected , or }")
            }
        }

        private fun readValue(): Any? {
            skipWs()
            return when (peek()) {
                '"' -> readString()
                '{' -> readObject()
                '[' -> readArray()
                't', 'f' -> readBool()
                'n' -> { i += 4; null }
                else -> readNumber()
            }
        }

        private fun readArray(): List<Any?> {
            expect('[')
            skipWs()
            val out = mutableListOf<Any?>()
            if (peek() == ']') { i++; return out }
            while (true) {
                skipWs()
                out.add(readValue())
                skipWs()
                if (peek() == ',') { i++; continue }
                if (peek() == ']') { i++; return out }
                throw IllegalArgumentException("expected , or ]")
            }
        }

        private fun readString(): String {
            expect('"')
            val sb = StringBuilder()
            while (peek() != '"') {
                val c = s[i++]
                if (c == '\\') {
                    when (val n = s[i++]) {
                        '"' -> sb.append('"')
                        '\\' -> sb.append('\\')
                        '/' -> sb.append('/')
                        'n' -> sb.append('\n')
                        'r' -> sb.append('\r')
                        't' -> sb.append('\t')
                        'u' -> { sb.append(s.substring(i, i + 4).toInt(16).toChar()); i += 4 }
                        else -> sb.append(n)
                    }
                } else sb.append(c)
            }
            expect('"')
            return sb.toString()
        }

        private fun readBool(): Boolean = if (s.startsWith("true", i)) { i += 4; true } else { i += 5; false }

        private fun readNumber(): Number {
            val start = i
            if (peek() == '-') i++
            while (i < s.length && (s[i].isDigit() || s[i] == '.' || s[i] == 'e' || s[i] == 'E' || s[i] == '+' || s[i] == '-')) i++
            val lit = s.substring(start, i)
            return if ('.' in lit || 'e' in lit || 'E' in lit) lit.toDouble() else lit.toLong()
        }

        private fun expect(c: Char) {
            if (s[i] != c) throw IllegalArgumentException("expected $c at $i")
            i++
        }
    }
}
