"use strict";

const { createApp } = require("./lib/create-app");

const port = parseInt(process.env.PORT || "5000", 10);
const app = createApp();

app.listen(port, "0.0.0.0", (err) => {
  if (err) {
    process.stderr.write(String(err) + "\n");
    process.exit(1);
  }
});
