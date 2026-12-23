// node psd.js <temp dir> <out.psd>   (needs: npm i ag-psd)
const { writePsdBuffer, readPsd } = require('ag-psd'), fs = require('fs'), path = require('path');
const [, , tmp, out] = process.argv, { w, h, tree } = JSON.parse(fs.readFileSync(path.join(tmp, 'tree.json')));
const px = (f, width, height) => ({ width, height, data: new Uint8ClampedArray(fs.readFileSync(path.join(tmp, f))) });
const node = n => n.children ? { name: n.name, opened: false, hidden: !!n.hidden, children: n.children.map(node) }
  : { name: n.name, left: n.left, top: n.top, right: n.left + n.w, bottom: n.top + n.h, imageData: px(n.file, n.w, n.h) };
const psd = { width: w, height: h, children: tree.map(node), imageData: px('flat.rgba', w, h) };
fs.writeFileSync(out, writePsdBuffer(psd, { generateThumbnail: false }));
const back = readPsd(fs.readFileSync(out), { skipLayerImageData: true, skipCompositeImageData: true, skipThumbnail: true });
console.log('re-read:', back.width + 'x' + back.height, back.children.map(g => g.name + ' (' + g.children.length + ')').join(', '), (fs.statSync(out).size / 1048576).toFixed(1) + ' MB');
