import Fastify from "fastify";

async function buildApp() {
  const app = Fastify();

  app.get("/health", async (_req, reply) => {
    return reply.code(200).send({ status: "ok" });
  });

  app.setNotFoundHandler(async (_req, reply) => {
    return reply.code(404).send({ error: "Not found" });
  });

  return app;
}

const port = Number(process.env.PORT ?? "5000");
void (async () => {
  const app = await buildApp();
  await app.listen({ port, host: "0.0.0.0" });
  process.stdout.write(`starter server listening on ${port}\n`);
})();
