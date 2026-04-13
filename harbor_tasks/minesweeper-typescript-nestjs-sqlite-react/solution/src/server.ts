import "reflect-metadata";
import { NestFactory } from "@nestjs/core";
import { AppModule } from "./app.module.js";
import { initDb } from "./db.js";

initDb();

async function bootstrap(): Promise<void> {
  const app = await NestFactory.create(AppModule, { bufferLogs: true });
  app.enableCors();
  const port = Number(process.env.PORT ?? "5000");
  await app.listen(port, "0.0.0.0");
  process.stdout.write(`server listening on ${port}\n`);
}

void bootstrap();
