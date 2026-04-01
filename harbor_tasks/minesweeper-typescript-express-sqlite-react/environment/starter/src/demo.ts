import fs from "node:fs";

const outputDir = "/app/output";
const outputPath = "/app/output/demo_result.json";

fs.mkdirSync(outputDir, { recursive: true });
fs.writeFileSync(
  outputPath,
  JSON.stringify(
    {
      gameId: "starter",
      outcome: "lost",
      moves: 1
    },
    null,
    2
  )
);
