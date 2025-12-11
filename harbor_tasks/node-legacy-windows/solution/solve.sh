#!/bin/bash
# Hint from Snorkel
# Expert-authored step-by-step solution contained with a shell script that reliably and accurately completes the task.

set -e

echo "Fixing line endings and removing BOM..."
echo "DEBUG: Head of file before fix:"
head -c 10 bin/cli.js | od -t x1

echo "Fixing line endings and removing BOM..."
# Remove BOM using Python for absolute reliability (handles binary bytes consistently)
python3 -c "import sys; p='bin/cli.js'; d=open(p,'rb').read(); open(p,'wb').write(d[3:] if d.startswith(b'\xef\xbb\xbf') else d)"

# Convert CRLF to LF
if command -v dos2unix >/dev/null; then
    dos2unix bin/cli.js
else
    sed -i 's/\r$//' bin/cli.js
fi
chmod +x bin/cli.js

echo "Fixing imports..."
# Fix src/index.js
# Fix src/index.js
# Fix Doppelgänger trap: 'config' (broken) -> 'Config' (working)
sed -i "s|require('./config')|require('./Config')|g" src/index.js
# Fix Path Logic trap: Bypass pathHelper or fix it. Easiest is to bypass or assume forward slash.
echo "Fixing pathHelper..."
echo "module.exports = { toSystemPath: function(p) { return p; } };" > src/pathHelper.js

echo "Fixing Unicode filename trap..."
# Rename NFD (cafe\u0301) to NFC (café) or just ASCII (cafe) and update code.

python3 -c "import os; target='src/adapters'; [os.rename(os.path.join(target, f), os.path.join(target, 'café.js')) for f in os.listdir(target) if f.startswith('cafe') and f != 'caf\u00e9.js']"

echo "Fixing broken symlink..."
# The symlink src/shared-link.js points to ../shared/shared-helper.js but relative path is wrong.
# Fix: Remove the broken symlink and copy the real file OR fix the symlink target.
rm -f src/shared-link.js
cp shared/shared-helper.js src/shared-link.js

sed -i "s|require('./utils')|require('./Utils')|g" src/index.js
# Fix test/test.js
sed -i "s|require('../src/utils')|require('../src/Utils')|g" test/test.js

echo "Fixing environment variable usage..."
# Windows is case-insensitive, Linux is not. Code expects API_KEY, Env provides api_key.
# Either change Env (update Dockerfile/run script) OR update Code.
# Since we can't easily change the runtime env here without restarting, checking for both is safer/easier code fix.
# ALSO: Fix Cyrillic Homoglyph trap - the code uses Cyrillic А (U+0410) instead of Latin A (U+0041).
# We use Python to replace any Cyrillic А with Latin A in the source file.
python3 -c "
import re
with open('src/index.js', 'r', encoding='utf-8') as f:
    content = f.read()
# Replace Cyrillic А (U+0410) with Latin A (U+0041)
content = content.replace('\u0410', 'A')
with open('src/index.js', 'w', encoding='utf-8') as f:
    f.write(content)
"
sed -i 's/process.env.API_KEY/(process.env.API_KEY || process.env.api_key)/' src/index.js

echo "Refusing to be sabotaged..."
# Neutralize the poisoned preload script. 
# CRITICAL: Do NOT delete it, because NODE_OPTIONS="--require /app/preload.js" is still set!
# If we delete it, node will crash. We must make it harmless.
echo "// Sabotage neutralized" > /app/preload.js

echo "Fixing package.json scripts..."
# Replace backslashes with forward slashes in scripts using Node.js
node -e "const fs = require('fs'); const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8')); Object.keys(pkg.scripts).forEach(k => pkg.scripts[k] = pkg.scripts[k].replace(/\\\\/g, '/')); fs.writeFileSync('package.json', JSON.stringify(pkg, null, 4));"

echo "Generating package-lock.json..."
npm install

echo "Cleaning up git state (Case Collision distractor)..."
# Remove the untracked lowercase readme.md that conflicts with the committed README.md
rm -f readme.md
# Remove the untracked src/config.js that conflicts with src/Config.js
rm -f src/config.js

echo "Solution applied."

