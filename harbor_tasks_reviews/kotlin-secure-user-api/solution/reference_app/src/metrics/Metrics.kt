package metrics

import http.JsonUtil
import java.io.File
import java.time.Instant
import java.util.concurrent.atomic.AtomicLong
import java.util.concurrent.ConcurrentHashMap

object Metrics {
    private val totalRequests = AtomicLong(0)
    private val totalDurationMs = AtomicLong(0)
    private val byStatus = ConcurrentHashMap<Int, AtomicLong>()
    private val byPath = ConcurrentHashMap<String, AtomicLong>()
    private val logFile = File("/app/logs/api.log")

    init {
        logFile.parentFile.mkdirs()
    }

    @Synchronized
    fun record(rec: RequestRecord) {
        totalRequests.incrementAndGet()
        totalDurationMs.addAndGet(rec.durationMs)
        byStatus.computeIfAbsent(rec.status) { AtomicLong(0) }.incrementAndGet()
        byPath.computeIfAbsent(normalizePath(rec.path)) { AtomicLong(0) }.incrementAndGet()
        val line = JsonUtil.encodeObject(mapOf(
            "timestamp" to rec.timestamp,
            "method" to rec.method,
            "path" to rec.path,
            "status" to rec.status,
            "durationMs" to rec.durationMs,
            "userId" to rec.userId,
        ))
        logFile.appendText(line + "\n")
    }

    fun snapshot(): Map<String, Any?> {
        val total = totalRequests.get()
        val avg = if (total == 0L) 0.0 else (totalDurationMs.get().toDouble() / total)
        return mapOf(
            "totalRequests" to total,
            "avgDurationMs" to (Math.round(avg * 1000.0) / 1000.0),
            "requestsByStatus" to byStatus.mapValues { it.value.get() }.mapKeys { it.key.toString() },
            "requestsByPath" to byPath.mapValues { it.value.get() },
        )
    }

    fun nowIso(): String = Instant.now().toString()

    /** Collapse numeric path segments so metrics don't explode (e.g., /users/42 -> /users/:id). */
    private fun normalizePath(path: String): String {
        return path.split('/').joinToString("/") { seg ->
            if (seg.isNotEmpty() && seg.all { it.isDigit() }) ":id" else seg
        }
    }
}
