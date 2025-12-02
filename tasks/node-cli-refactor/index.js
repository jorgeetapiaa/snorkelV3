const fs = require('fs');
const path = require('path');

const args = process.argv.slice(2);
let configPath = 'config.json';
let manifestPath = null;
let outDir = 'output';
let format = 'text';
let verbose = false;

// Manual arg parsing
for (let i = 0; i < args.length; i++) {
    if (args[i] === '--config') {
        configPath = args[i + 1];
        i++;
    } else if (args[i] === '--manifest') {
        manifestPath = args[i + 1];
        i++;
    } else if (args[i] === '--out-dir') {
        outDir = args[i + 1];
        i++;
    } else if (args[i] === '--format') {
        format = args[i + 1];
        i++;
    } else if (args[i] === '--verbose') {
        verbose = true;
    }
}

if (!manifestPath) {
    console.error('Usage: node index.js --manifest <filepath> [--config <file>] [--out-dir <dir>] [--format <json|text>] [--verbose]');
    process.exit(1);
}

if (verbose) console.log('Starting processing...');

// Callback hell begins
fs.readFile(configPath, 'utf8', (err, configData) => {
    let config = {};
    if (!err) {
        try {
            config = JSON.parse(configData);
        } catch (e) {
            // ignore config error, use defaults
        }
    }

    // Merge config
    if (config.outDir) outDir = config.outDir;
    if (config.format) format = config.format;
    if (config.verbose) verbose = config.verbose;

    fs.readFile(manifestPath, 'utf8', (err, manifestData) => {
        if (err) {
            console.error('Error reading manifest:', err.message);
            process.exit(1);
        }

        let files = [];
        try {
            files = JSON.parse(manifestData);
        } catch (e) {
            // Maybe it's a newline separated list?
            files = manifestData.split('\n').filter(f => f.trim());
        }

        if (!fs.existsSync(outDir)) {
            fs.mkdirSync(outDir, { recursive: true });
        }

        let processedCount = 0;

        function processNext(index) {
            if (index >= files.length) {
                console.log('Processing complete.');
                return;
            }

            const file = files[index];
            if (verbose) console.log('Processing:', file);

            fs.readFile(file, 'utf8', (err, content) => {
                if (err) {
                    console.error('Failed to read file:', file);
                    // Continue to next
                    processNext(index + 1);
                    return;
                }

                let result = [];
                const ext = path.extname(file);

                if (ext === '.csv') {
                    // Manual CSV parsing
                    const lines = content.split('\n');
                    const headers = lines[0].split(',');
                    for (let j = 1; j < lines.length; j++) {
                        if (!lines[j].trim()) continue;
                        const values = lines[j].split(',');
                        let obj = {};
                        for (let k = 0; k < headers.length; k++) {
                            obj[headers[k].trim()] = values[k] ? values[k].trim() : '';
                        }
                        result.push(obj);
                    }
                } else if (ext === '.log') {
                    // Manual Log parsing [TIMESTAMP] [LEVEL] Message
                    const lines = content.split('\n');
                    for (let j = 0; j < lines.length; j++) {
                        const line = lines[j];
                        const match = line.match(/^\[(.*?)\] \[(.*?)\] (.*)$/);
                        if (match) {
                            result.push({
                                timestamp: match[1],
                                level: match[2],
                                message: match[3]
                            });
                        }
                    }
                } else {
                    // Default text
                    result = { content: content, length: content.length };
                }

                const outFile = path.join(outDir, path.basename(file) + (format === 'json' ? '.json' : '.txt'));

                let outputContent = '';
                if (format === 'json') {
                    outputContent = JSON.stringify(result, null, 2);
                } else {
                    if (Array.isArray(result)) {
                        outputContent = result.map(r => JSON.stringify(r)).join('\n');
                    } else {
                        outputContent = String(result.content);
                    }
                }

                fs.writeFile(outFile, outputContent, (err) => {
                    if (err) console.error('Error writing:', outFile);
                    else if (verbose) console.log('Wrote:', outFile);

                    processNext(index + 1);
                });
            });
        }

        processNext(0);
    });
});
