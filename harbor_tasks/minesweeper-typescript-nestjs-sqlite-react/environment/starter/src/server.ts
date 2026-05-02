import "reflect-metadata";
import { Controller, Get, Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { GamesController } from "./games.controller.js";

@Controller()
class HealthController {
  @Get("health")
  health(): { status: string } {
    return { status: "ok" };
  }
}

@Module({
  controllers: [HealthController, GamesController]
})
class AppModule {}

async function bootstrap(): Promise<void> {
  const app = await NestFactory.create(AppModule, { bufferLogs: true });
  app.enableCors();
  const port = Number(process.env.PORT ?? "5000");
  await app.listen(port, "0.0.0.0");
  process.stdout.write(`starter server listening on ${port}\n`);
}

void bootstrap();
