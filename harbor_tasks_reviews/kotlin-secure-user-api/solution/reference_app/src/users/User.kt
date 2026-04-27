package users

data class User(
    val id: Long,
    val username: String,
    val fullName: String,
    val role: String,
    val createdAt: String,
    val updatedAt: String
)
