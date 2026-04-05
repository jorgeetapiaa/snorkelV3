# Activity export from a flaky paginated API

We're wiring a one-off Java CLI that hits a local Express-style API, normalizes user/activity JSON, drops it into SQLite, and writes a small CSV. Keep everything in /app/ExportActivityCsv.java.

CI builds it with gson + sqlite-jdbc + slf4j on the classpath. Compile: javac -cp /usr/share/java/gson.jar:/usr/share/java/sqlite-jdbc.jar:/usr/share/java/slf4j-api.jar:/usr/share/java/slf4j-nop.jar /app/ExportActivityCsv.java. Run: java -cp /app:/usr/share/java/gson.jar:/usr/share/java/sqlite-jdbc.jar:/usr/share/java/slf4j-api.jar:/usr/share/java/slf4j-nop.jar ExportActivityCsv.

Base URL is http://127.0.0.1:5000 unless API_BASE_URL overrides it. Pull GET /api/activities?page=N (page numbers start at 1) until you've covered total_pages. Duplicate ids across pages should become one user with activities merged.

Response shape:

    {
      "users": [
        {
          "id": "<string>",
          "name": "<string|null>",
          "active": <boolean>,
          "activities": [
            { "type": "<string>", "timestamp": "<string>" }
          ]
        }
      ],
      "page": <number>,
      "total_pages": <number>
    }

Milestone 1. Ship /app/ExportActivityCsv.java, respect API_BASE_URL, and prove connectivity with at least one successful request to the activities endpoint.
