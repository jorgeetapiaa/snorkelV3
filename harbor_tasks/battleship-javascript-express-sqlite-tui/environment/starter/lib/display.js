"use strict";

const blessed = require("blessed");

/**
 * Display content using a blessed terminal box, or fall back to plain stdout
 * when not running in a TTY.
 */
function displayBoard(content) {
  if (process.stdout.isTTY) {
    const screen = blessed.screen({ smartCSR: true });
    const box = blessed.box({
      content,
      top: "center",
      left: "center",
      width: "shrink",
      height: "shrink",
      border: { type: "line" },
      style: { border: { fg: "cyan" } },
    });
    screen.append(box);
    screen.render();
    screen.destroy();
  } else {
    process.stdout.write(content + "\n");
  }
}

module.exports = { displayBoard };
