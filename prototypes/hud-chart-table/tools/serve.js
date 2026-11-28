// Serve one folder's PNGs on 127.0.0.1:<port> for the Studio MCP's upload_image (it only takes http URLs).
const http = require('http'), fs = require('fs'), path = require('path');
const dir = process.argv[2], port = +process.argv[3];
http.createServer((q, r) => fs.readFile(path.join(dir, path.basename(q.url)), (e, b) => {
  if (e) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'Content-Type': 'image/png' }); r.end(b);
})).listen(port, '127.0.0.1', () => console.log('serving', dir, 'on', port));
