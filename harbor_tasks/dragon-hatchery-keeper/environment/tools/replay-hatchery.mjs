#!/usr/bin/env node
import { pathToFileURL } from "node:url";
import { readFile } from "node:fs/promises";
import { replayCampaign } from "../hatchery/engine.mjs";

if (process.argv.length !== 4) {
  process.stderr.write("usage: replay-hatchery.mjs POLICY_PATH CAMPAIGN_PATH_OR_DASH\n");
  process.exitCode = 2;
} else {
  try {
    let raw = "";
    if (process.argv[3] === "-") {
      for await (const chunk of process.stdin) raw += chunk;
    } else {
      raw = await readFile(process.argv[3], "utf8");
    }
    const policy = await import(`${pathToFileURL(process.argv[2]).href}?run=${Date.now()}`);
    const campaign = JSON.parse(raw);
    const result = await replayCampaign(campaign, policy);
    process.stdout.write(`${JSON.stringify(result)}\n`);
  } catch (error) {
    process.stderr.write(`${error.stack ?? error.message}\n`);
    process.exitCode = 1;
  }
}
