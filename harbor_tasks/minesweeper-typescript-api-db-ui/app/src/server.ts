import express from "express";

const app = express();

app.use(express.json());

app.get("/health", (_req, res) => {
  res.status(200).json({ status: "ok" });
});

app.use((_req, res) => {
  res.status(404).json({ error: "Not found" });
});

const port = Number(process.env.PORT ?? "5000");
app.listen(port, "0.0.0.0", () => {
  process.stdout.write(`starter server listening on ${port}\n`);
});
