const http = require('http');
const fs = require('fs');

const PORT = 4873;
const TOKEN = 'secret-token-123';
const PACKAGE_NAME = '@private/utils';
const VERSION = '1.0.0';
const TARBALL_FILE = 'package.tgz';

const server = http.createServer((req, res) => {
  console.log(`${req.method} ${req.url}`);
  console.log('Headers:', req.headers);
  const auth = req.headers.authorization;
  const isAuth = auth && auth.includes(TOKEN);

  // Handle tarball download
  if (req.url.endsWith('.tgz')) {
    if (!isAuth) {
        console.log('Auth failed for tarball');
        res.writeHead(401, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'unauthorized' }));
        return;
    }
    console.log('Serving tarball');
    res.writeHead(200, { 'Content-Type': 'application/octet-stream' });
    fs.createReadStream(TARBALL_FILE).pipe(res);
    return;
  }

  // Handle package metadata
  // URL for @private/utils is /@private%2futils
  if (req.url.includes('private') && req.url.includes('utils')) {
    if (!isAuth) {
      console.log('Auth failed for metadata');
      res.writeHead(401, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: 'unauthorized' }));
      return;
    }
    
    console.log('Serving metadata');
    const metadata = {
      name: PACKAGE_NAME,
      'dist-tags': { latest: VERSION },
      versions: {
        [VERSION]: {
          name: PACKAGE_NAME,
          version: VERSION,
          dist: {
            // The tarball URL must be reachable by the client
            // We use the service name 'registry'
            tarball: `http://registry:4873/${PACKAGE_NAME}/-/${VERSION}.tgz`
          }
        }
      }
    };
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(metadata));
    return;
  }

  res.writeHead(404);
  res.end('Not found');
});

server.listen(PORT, () => {
  console.log(`Mock registry running on port ${PORT}`);
});
