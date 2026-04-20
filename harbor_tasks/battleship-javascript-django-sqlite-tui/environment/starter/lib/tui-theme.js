"use strict";

/**
 * Blessed box options for centered board content.
 * @param {string} content
 */
function buildTuiBoxOptions(content) {
  return {
    content,
    top: "center",
    left: "center",
    width: "shrink",
    height: "shrink",
    border: { type: "line" },
    style: { border: { fg: "cyan" } },
  };
}

module.exports = { buildTuiBoxOptions };
