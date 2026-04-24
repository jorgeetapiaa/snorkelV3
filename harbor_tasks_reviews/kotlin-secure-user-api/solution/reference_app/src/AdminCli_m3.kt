import db.Migrations
import http.JsonUtil
import metrics.Metrics
import users.UserStore

fun main(args: Array<String>) {
    if (args.isEmpty()) {
        System.err.println("usage: api-admin <bootstrap-admin|metrics> [args...]")
        kotlin.system.exitProcess(2)
    }
    when (args[0]) {
        "bootstrap-admin" -> {
            if (args.size != 3) {
                System.err.println("usage: api-admin bootstrap-admin <username> <password>")
                kotlin.system.exitProcess(2)
            }
            Migrations.ensureSchema()
            val username = args[1]
            if (UserStore.find(username) != null) {
                System.err.println("user already exists: $username")
                kotlin.system.exitProcess(1)
            }
            val u = UserStore.create(username, args[2], fullName = username, role = "admin")
            println("admin created: id=${u.id} username=${u.username}")
        }
        "metrics" -> {
            println(JsonUtil.encodeObject(Metrics.snapshot()))
        }
        else -> {
            System.err.println("unknown subcommand: ${args[0]}")
            kotlin.system.exitProcess(2)
        }
    }
}
