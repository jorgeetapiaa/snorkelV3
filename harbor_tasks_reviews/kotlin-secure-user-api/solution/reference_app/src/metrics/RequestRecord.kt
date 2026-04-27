package metrics

data class RequestRecord(
    val timestamp: String,
    val method: String,
    val path: String,
    val status: Int,
    val durationMs: Long,
    val userId: Long?
)
