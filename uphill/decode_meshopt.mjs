// Decode verified GLBs with the pinned, MIT-licensed meshoptimizer runtime.
// Original compressed bytes remain in BIN so embedded image offsets are stable.
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';

const [input, output, runtimeRoot] = process.argv.slice(2);
if (!input || !output || !runtimeRoot) throw new Error('Usage: decode_meshopt.mjs input.glb output.glb runtime-dir');
const require = createRequire(path.join(path.resolve(runtimeRoot), 'package.json'));
const {MeshoptDecoder} = require('meshoptimizer');
await MeshoptDecoder.ready;
const glb = fs.readFileSync(input);
if (glb.readUInt32LE(0) !== 0x46546c67 || glb.readUInt32LE(4) !== 2 || glb.readUInt32LE(8) !== glb.length) {
  throw new Error('Invalid GLB v2 header');
}
let doc, binary;
for (let pos = 12; pos < glb.length;) {
  const len = glb.readUInt32LE(pos), kind = glb.readUInt32LE(pos + 4);
  const bytes = glb.subarray(pos + 8, pos + 8 + len);
  if (kind === 0x4e4f534a) doc = JSON.parse(bytes.toString('utf8'));
  if (kind === 0x004e4942) binary = bytes;
  pos += 8 + len;
}
if (!doc || !binary) throw new Error('GLB must contain JSON and BIN');
const chunks = [binary];
let byteLength = binary.length, decoded = 0;
for (const view of doc.bufferViews ?? []) {
  const ext = view.extensions?.EXT_meshopt_compression;
  if (!ext) continue;
  if (ext.buffer !== 0) throw new Error('Only embedded source BIN supported');
  const pad = (4 - (byteLength % 4)) % 4;
  if (pad) { chunks.push(Buffer.alloc(pad)); byteLength += pad; }
  const bytes = Buffer.alloc(ext.count * ext.byteStride);
  const source = binary.subarray(ext.byteOffset ?? 0, (ext.byteOffset ?? 0) + ext.byteLength);
  MeshoptDecoder.decodeGltfBuffer(bytes, ext.count, ext.byteStride, source, ext.mode, ext.filter ?? 'NONE');
  view.buffer = 0;
  view.byteOffset = byteLength;
  view.byteLength = bytes.length;
  delete view.extensions.EXT_meshopt_compression;
  if (!Object.keys(view.extensions).length) delete view.extensions;
  chunks.push(bytes); byteLength += bytes.length; decoded++;
}
if ((doc.bufferViews ?? []).some(v => v.buffer !== 0)) throw new Error('Unresolved external buffer view');
doc.buffers = [{byteLength}];
for (const key of ['extensionsRequired', 'extensionsUsed']) {
  if (doc[key]) doc[key] = doc[key].filter(x => x !== 'EXT_meshopt_compression');
}
doc.asset.extras = {...doc.asset.extras, preparation: 'Lossless EXT_meshopt_compression decode using meshoptimizer 0.23.0'};
const jsonBytes = Buffer.from(JSON.stringify(doc));
const json = Buffer.concat([jsonBytes, Buffer.alloc((4 - jsonBytes.length % 4) % 4, 0x20)]);
const bin = Buffer.concat([...chunks, Buffer.alloc((4 - byteLength % 4) % 4)]);
const header = Buffer.alloc(12), jHeader = Buffer.alloc(8), bHeader = Buffer.alloc(8);
header.writeUInt32LE(0x46546c67, 0); header.writeUInt32LE(2, 4); header.writeUInt32LE(28 + json.length + bin.length, 8);
jHeader.writeUInt32LE(json.length, 0); jHeader.writeUInt32LE(0x4e4f534a, 4);
bHeader.writeUInt32LE(bin.length, 0); bHeader.writeUInt32LE(0x004e4942, 4);
fs.mkdirSync(path.dirname(path.resolve(output)), {recursive: true});
fs.writeFileSync(output, Buffer.concat([header, jHeader, json, bHeader, bin]));
process.stdout.write(JSON.stringify({input, output, decoded_buffer_views: decoded, bytes: 28 + json.length + bin.length}) + '\n');
