const fs = require('node:fs');

function jpegSize(file) {
  const d = fs.readFileSync(file); let o = 2;
  if (d[0] !== 0xff || d[1] !== 0xd8) return null;
  while (o + 8 < d.length) {
    if (d[o] !== 0xff) { o++; continue; }
    while (d[o] === 0xff) o++;
    const m = d[o++]; if (m === 0xd9 || m === 0xda) break;
    const len = d.readUInt16BE(o);
    if ([0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf].includes(m)) return { w: d.readUInt16BE(o + 5), h: d.readUInt16BE(o + 3) };
    o += len;
  }
  return null;
}

function webpSize(file) {
  const d = fs.readFileSync(file);
  if (d.length < 30 || d.toString('ascii',0,4) !== 'RIFF' ||
      d.toString('ascii',8,12) !== 'WEBP' || d.readUInt32LE(4)+8 !== d.length) return null;
  switch (d.toString('ascii',12,16)) {
    case 'VP8X': return { w:d.readUIntLE(24,3)+1, h:d.readUIntLE(27,3)+1 };
    case 'VP8 ': return { w:d.readUInt16LE(26) & 0x3fff, h:d.readUInt16LE(28) & 0x3fff };
    case 'VP8L': {
      const size=d.readUInt32LE(21);
      return { w:1+(size & 0x3fff), h:1+((size >>> 14) & 0x3fff) };
    }
    default: return null;
  }
}
module.exports = { jpegSize, webpSize };
