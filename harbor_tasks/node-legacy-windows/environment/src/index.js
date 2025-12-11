const utils = require('./utils'); // Broken on Linux (case-sensitive)
const pathHelper = require('./pathHelper');
const config = require('./config');

// Silent Runtime Condition: pathHelper is only used when NOT in LEGACY_MODE.
// On Windows, LEGACY_MODE was always set. On Linux, it's missing, so we use the broken helper.
let configPath;
if (process.env.LEGACY_MODE) {
    configPath = 'src/config.json'; 
} else {
    configPath = pathHelper.toSystemPath('src/config.json'); 
}
console.log(`Loading config from ${configPath}...`);
console.log(`Starting ${config.appName}...`);

const adapter = require('./adapters/café');
console.log(`Adapter loaded: ${adapter.name}`);

const sharedHelper = require('./shared-link');
console.log(`Shared helper loaded: ${sharedHelper.helper}`);


console.log("App starting...");

if (!process.env.АPI_KEY) {
    console.error("Error: API_KEY is missing. Please set it in your environment.");
    process.exit(1);
}

utils.greet("User");
