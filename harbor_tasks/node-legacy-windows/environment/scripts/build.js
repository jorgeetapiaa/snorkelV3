const fs = require('fs');
console.log("Building...");
if (!fs.existsSync('dist')) {
    fs.mkdirSync('dist');
}
fs.writeFileSync('dist/output.txt', 'Build complete');
console.log("Build done.");
