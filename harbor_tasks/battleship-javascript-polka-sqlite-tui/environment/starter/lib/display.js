"use strict";

const blessed = require("blessed");
const { buildTuiBoxOptions } = require("./tui-theme");
const { isInteractiveStdout } = require("./terminal");

/**
 * Display content using a blessed terminal box, or fall back to plain stdout.
 */
function displayBoard(content) {
  if (isInteractiveStdout()) {
    const screen = blessed.screen({ smartCSR: true });
    const box = blessed.box(buildTuiBoxOptions(content));
    screen.append(box);
    screen.render();
    screen.destroy();
  } else {
    process.stdout.write(`${content}\n`);
  }
}

module.exports = { displayBoard };
