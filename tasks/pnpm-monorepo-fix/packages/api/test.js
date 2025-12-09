const assert = require('assert');
const api = require('./index');

assert.strictEqual(api.run(), 3);
console.log('API tests passed');

// Write marker file for verification
const fs = require('fs');
const path = require('path');
// Write the secret token + node version for verification
const content = `${process.env.TEST_SECRET || 'NO_SECRET'}\n${process.version}`;
fs.writeFileSync(path.join(__dirname, '../../api_marker.txt'), content);
