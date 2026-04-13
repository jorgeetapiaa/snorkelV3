import { Module } from "@nestjs/common";
import { GamesController } from "./games.controller.js";
import { HealthController } from "./health.controller.js";

@Module({
  controllers: [HealthController, GamesController]
})
export class AppModule {}
