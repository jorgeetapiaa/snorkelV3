package db

import java.sql.Connection
import java.sql.DriverManager

object Db {
    private val url = "jdbc:sqlite:/app/data/api.db"

    fun connect(): Connection {
        Class.forName("org.sqlite.JDBC")
        val c = DriverManager.getConnection(url)
        c.createStatement().use { it.execute("PRAGMA foreign_keys = ON") }
        return c
    }
}
