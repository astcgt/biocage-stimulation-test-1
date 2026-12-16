// Dumps the resolved blocks (with figure pixel sizes) as JSON for page_estimate.py.
const path = require('path'), fs = require('fs');
const HERE = __dirname;
const { blocks } = require(path.join(HERE, 'resolve_refs.js'))(require(path.join(HERE, 'content15.js')));
for (const b of blocks) if (b.t === 'figure') { const buf = fs.readFileSync(path.join(HERE, b.files[0])); b.px = [buf.readUInt32BE(16), buf.readUInt32BE(20)]; }
process.stdout.write(JSON.stringify(blocks));
