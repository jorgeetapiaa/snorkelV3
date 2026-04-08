package com.battleship;

import io.javalin.Javalin;

/**
 * HTTP entry point. Configure Javalin routes and start the server.
 */
public class ServerMain {

    public static void main(String[] args) {
        int port = Integer.parseInt(System.getenv().getOrDefault("PORT", "5000"));

        Javalin app = Javalin.create();

        // TODO: register routes (POST /register, POST /games, etc.)

        app.start("0.0.0.0", port);
    }
}
