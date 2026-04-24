package db

import java.io.File

object Migrations {
    fun ensureSchema() {
        val schema = File("/app/sql/schema.sql").readText()
        Db.connect().use { conn ->
            conn.createStatement().use { st ->
                for (stmt in schema.split(";").map { it.trim() }.filter { it.isNotEmpty() }) {
                    st.execute(stmt)
                }
            }
        }
    }
}
