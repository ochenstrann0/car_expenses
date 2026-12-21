// Из корня проекта запустить node scripts/export_bbv1.cjs
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const sharp = require('sharp');
const root = path.join(__dirname, '..', 'diagrams');
const { size, nodes, flows, pairedLabels, composition, bridgeOver } =
  JSON.parse(fs.readFileSync(path.join(root, 'src/08_bbv1.json'), 'utf8'));

const ink = '#152935';
const edge = '#355367';
const boundaryFill = '#edf8fc';
const [width, height] = size;
const escapeText = text => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const icons = {
  BusinessActor: '<circle cx="10" cy="4" r="3"/><path d="M10 7v9m-6-5h12m-6 5-5 5m5-5 5 5"/>',
  BusinessRole: '<rect x="1" y="5" width="21" height="12" rx="6"/><path d="M16 5c-2 2-2 10 0 12"/>',
  ApplicationComponent: '<path d="M5 6V2h15v19H5v-4m0-4v-3"/><path d="M1 6h9v4H1zm0 7h9v4H1z"/>'
};
const out = [`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="title">`,
  '<title id="title">BBV 1 · Функциональная декомпозиция системы учёта расходов</title>',
  `<defs><marker id="flow-arrow" viewBox="0 0 12 10" refX="12" refY="5" markerWidth="12" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0 12 5 0 10Z" fill="${edge}"/></marker></defs>`,
  `<rect width="${width}" height="${height}" fill="white"/>`,
  `<path d="M24 60H${width - 24}" stroke="#c6d6de"/>`];
const probes = [];

function text(x, y, value, fontSize, maxWidth, { anchor = 'middle', weight = 400 } = {}) {
  const font = `font-family="Arial, sans-serif" font-size="${fontSize}" font-weight="${weight}"`;
  probes.push({ value, font, maxWidth });
  out.push(`<text x="${x}" y="${y}" ${font} text-anchor="${anchor}" fill="${ink}">${escapeText(value)}</text>`);
}

function drawNode(id, { box: [x, y, w, h], type, label }) {
  const boundary = id === composition.whole;
  const fill = boundary ? boundaryFill : type === 'ApplicationComponent'
    ? id === 'B01' ? '#bce6f6' : '#d7eff8'
    : '#fff1be';
  out.push(`<g id="${id}" data-type="${type}"${boundary ? ` data-composition-parts="${composition.parts.join(' ')}"` : ''}>`,
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="${edge}" stroke-width="${boundary ? 2 : 1.5}"/>`,
    `<g transform="translate(${x + w - 35} ${y + 10})" fill="none" stroke="${ink}" stroke-width="1.5">${icons[type]}</g>`);
  if (boundary) {
    text(x + 22, y + 32, label[0], 22, w - 75, { anchor: 'start', weight: 700 });
  } else if (['B02', 'B03', 'B04', 'B05', 'B06'].includes(id)) {
    const [identifier, name] = label[0].split(' · ');
    text(x + 12, y + 21, `${identifier} · ${label[2]}`, 15, w - 58, { anchor: 'start', weight: 700 });
    text(x + w / 2, y + h / 2 + 3, name, id === 'B06' ? 18 : 20, w - 16, { weight: 700 });
    text(x + w / 2, y + h / 2 + 27, label[1], 17, w - 16);
  } else {
    const idOnly = /^[AB]\d+$/.test(label[0]);
    const start = y + h / 2 - (label.length - 1) * 23 / 2 + 5;
    label.forEach((value, i) => {
      const main = idOnly ? i === 1 : i === 0;
      const fontSize = main ? 19 : 17;
      text(x + w / 2, start + i * 23, value, fontSize, w - 16, { weight: main ? 700 : 400 });
    });
  }
  out.push('</g>');
}

function pathPoints(sourceId, targetId, [route, start, lane, end]) {
  const a = nodes[sourceId].box, b = nodes[targetId].box;
  if (route === 'right') return [[a[0] + a[2], start], [lane, start], [lane, end], [b[0] + b[2], end]];
  if (route === 'h') return [[a[0] < b[0] ? a[0] + a[2] : a[0], start],
    [a[0] < b[0] ? b[0] : b[0] + b[2], start]];
  assert.equal(route, 'v');
  return [[start, a[1] < b[1] ? a[1] + a[3] : a[1]],
    [start, a[1] < b[1] ? b[1] : b[1] + b[3]]];
}

const segments = points => points.slice(1).map((second, i) => [points[i], second]);
const pathData = points => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x} ${y}`).join('');
const resolved = flows.map(([ids, from, to, route, label]) => ({
  ids, from, to, route, label, points: pathPoints(from, to, route)
}));
const arrowStyle = `fill="none" stroke="${edge}" stroke-width="2" stroke-dasharray="7 5"`;

text(24, 42, 'BBV 1 · Функциональная декомпозиция', 32, width - 260, { anchor: 'start', weight: 700 });
text(width - 24, 41, 'ArchiMate · Flow', 19, 190, { anchor: 'end' });
Object.entries(nodes).forEach(([id, node]) => drawNode(id, node));

for (const { ids, from, to, points } of resolved) {
  out.push(`<g id="${ids.join('-')}" data-flow-ids="${ids.join(' ')}" data-source="${from}" data-target="${to}" data-relationship="Flow">`,
    `<path d="${pathData(points)}" ${arrowStyle} marker-end="url(#flow-arrow)"/></g>`);
}

for (const { ids, points } of resolved.filter(row => bridgeOver.includes(row.ids[0]))) {
  for (const [[ax, ay], [bx, by]] of segments(points)) {
    if (ay !== by) continue;
    for (const other of resolved.filter(row => !bridgeOver.includes(row.ids[0]))) {
      for (const [[cx, cy], [dx, dy]] of segments(other.points)) {
        if (cx !== dx || cx <= Math.min(ax, bx) || cx >= Math.max(ax, bx)
          || ay <= Math.min(cy, dy) || ay >= Math.max(cy, dy)) continue;
        out.push(`<g data-crossing="${ids[0]} ${other.ids[0]}"><path d="M${cx - 7} ${ay}h14" fill="none" stroke="${boundaryFill}" stroke-width="10"/><path d="M${cx - 7} ${ay}h14" ${arrowStyle}/></g>`);
      }
    }
  }
}

for (const { points, from, to: target, label } of resolved.filter(row => row.label.length)) {
  const [[x, y], [to]] = points;
  const leftBoundary = [from, target].some(id => id === 'A01' || id === 'A02');
  const left = Math.min(x, to);
  const right = leftBoundary ? nodes.SYS.box[0] : [from, target].includes('A03') ? nodes.SYS.box[0] + nodes.SYS.box[2] : Math.max(x, to);
  label.forEach((value, i) => text((left + right) / 2, y - 10 - (label.length - 1 - i) * 21,
    value, from === 'B02' || from === 'B05' ? 17 : 18, right - left - 12));
}
for (const { at: [x, y], rotate, ids, label } of pairedLabels) {
  if (rotate) {
    out.push(`<g transform="translate(${x} ${y}) rotate(${rotate})" data-flow-caption="${ids.join(' ')}">`);
    text(0, 0, label[0], 17, 118);
    out.push('</g>');
  } else {
    out.push(`<g data-flow-caption="${ids.join(' ')}">`);
    label.forEach((value, i) => text(x, y + i * 20, value, 17, x > 1024 ? 54 : 174));
    out.push('</g>');
  }
}
text(24, 901, 'Справа внутри SYS', 18, 175, { anchor: 'start', weight: 700 });
text(211, 901, 'I17–I18 — оплата и связь · I15–I16 — допуск сводки · I21–I22 — открытый план. Контракты X, I и IF приведены в реестре.', 18,
  width - 240, { anchor: 'start' });
out.push('</svg>');

async function render() {
  const overflow = [];
  for (const { value, font, maxWidth } of probes) {
    const sample = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="80"><text x="10" y="50" ${font}>${escapeText(value)}</text></svg>`);
    const { info } = await sharp(sample).trim().png().toBuffer({ resolveWithObject: true });
    if (info.width > maxWidth) overflow.push(`${value} / ${info.width} > ${maxWidth}`);
  }
  assert.equal(overflow.length, 0, overflow.join('\n'));
  const svg = out.join('\n') + '\n';
  fs.writeFileSync(path.join(root, 'svg/08_bbv1.svg'), svg);
  const info = await sharp(Buffer.from(svg), { density: 216 }).png().toFile(path.join(root, 'png/08_bbv1.png'));
  console.log('BBV 1', info.width, info.height);
}

render().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
