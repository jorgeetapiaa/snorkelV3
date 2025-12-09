const assert = require('assert');
const core = require('./index');

assert.strictEqual(core.add(1, 2), 3);
console.log('Core tests passed');

// Write marker file for verification
const fs = require('fs');
const path = require('path');
const _ = require('lodash');

// Write the secret token + node version + lodash version for verification
// We reverse the secret using lodash to ensure complex logic invocation
const secret = process.env.TEST_SECRET || 'NO_SECRET';
const reversedSecret = _.reverse(_.split(secret, '')).join('');
const content = `${reversedSecret}\n${process.version}\n${_.VERSION}`;

fs.writeFileSync(path.join(__dirname, '../../core_marker.txt'), content);
