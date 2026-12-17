// Из корня проекта запустить node scripts/export_context.cjs
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const sharp = require('sharp');

const diagrams = path.join(__dirname, '..', 'diagrams');
const model = JSON.parse(fs.readFileSync(path.join(diagrams, 'src/08_context.json'), 'utf8'));
const colors = { ink: '#152935', edge: '#304654', business: '#fff2bf', app: '#ddf2fb', system: '#bfe8f7' };
const escapeText = text => text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const icons = {
  BusinessActor: '<circle cx="10" cy="4" r="3"/><path d="M10 7v9m-6-5h12m-6 5-5 5m5-5 5 5"/>',
  BusinessRole: '<rect x="1" y="5" width="21" height="12" rx="6"/><path d="M16 5c-2 2-2 10 0 12"/>',
  ApplicationComponent: '<path d="M5 6V2h15v19H5v-4m0-4v-3"/><path d="M1 6h9v4H1zm0 7h9v4H1z"/>'
};

function edgeCoordinates(from, to, axis, at, id) {
  const horizontal = axis === 'h';
  assert(horizontal || axis === 'v', id);
  const along = horizontal ? 0 : 1;
  const across = 1 - along;
  const [a, b] = [from, to].map(box => {
    assert(at > box[across] && at < box[across] + box[across + 2], id);
    return [box[along], box[along] + box[along + 2]];
  });
  assert(a[1] < b[0] || b[1] < a[0], id);
  const [start, end] = a[1] < b[0] ? [a[1], b[0]] : [a[0], b[1]];
  return horizontal ? [start, at, end, at] : [at, start, at, end];
}

function createSvg(layout) {
  const [width, height] = layout.size;
  const probes = [];
  const out = [`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="title description">`,
    `<title id="title">${layout.heading}</title>`,
    '<desc id="description">Автовладелец, администратор и собственный сервис уведомлений обмениваются сведениями с системой учёта расходов. Пунктирные стрелки Flow показывают направления X01–X12.</desc>',
    `<defs><marker id="flow-arrow" viewBox="0 0 12 10" refX="12" refY="5" markerWidth="12" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0 12 5 0 10Z" fill="${colors.edge}"/></marker></defs>`,
    `<rect width="${width}" height="${height}" fill="#ffffff"/>`,
    `<path d="M32 69H${width - 32}" stroke="#c6d6de"/>`];

  function text(x, y, value, size, weight, anchor, maxWidth) {
    const font = `font-family="Arial, sans-serif" font-size="${size}" font-weight="${weight}"`;
    assert(x > 0 && x < width && y > size && y < height, value);
    probes.push({ value, font, maxWidth });
    out.push(`<text x="${x}" y="${y}" ${font} text-anchor="${anchor}" fill="${colors.ink}">${escapeText(value)}</text>`);
  }

  text(32, 49, layout.heading, 31, 700, 'start', width - 380);
  text(width - 32, 48, 'ArchiMate · Flow', 18, 400, 'end', 200);

  for (const [id, element] of Object.entries(model.elements)) {
    const [x, y, w, h] = layout.boxes[id];
    const system = id === 'SYS';
    const fill = system ? colors.system : element.layer === 'Business' ? colors.business : colors.app;
    const titleSize = system ? 23 : id === 'A03' ? 17 : id === 'A02' ? 18 : 20;
    const titleSpacing = titleSize + 6;
    const middle = x + w / 2;
    out.push(`<g id="${id}" data-type="${element.type}" data-layer="${element.layer}">`,
      `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" stroke="${colors.edge}" stroke-width="${system ? 2.5 : 1.5}"/>`,
      `<g transform="translate(${x + w - 33} ${y + 11})" fill="none" stroke="${colors.ink}" stroke-width="1.5">${icons[element.type]}</g>`);
    const nameStart = y + h / 2 - (element.name.length - 1) * titleSpacing / 2 + 9;
    text(middle, nameStart - 27, system ? 'Граница системы' : id, 14, 700, 'middle', w - 24);
    element.name.forEach((line, index) => {
      text(middle, nameStart + index * titleSpacing, line, titleSize, 700, 'middle', w - 18);
    });
    out.push('</g>');
  }

  for (const [id, flow] of Object.entries(model.flows)) {
    const [axis, at, side] = layout.ports[id];
    const [x1, y1, x2, y2] = edgeCoordinates(layout.boxes[flow.from], layout.boxes[flow.to], axis, at, id);
    out.push(`<g id="${id}" data-source="${flow.from}" data-target="${flow.to}" data-relationship="Flow">`,
      `<path d="M${x1} ${y1}L${x2} ${y2}" fill="none" stroke="${colors.edge}" stroke-width="2" stroke-dasharray="7 5" marker-end="url(#flow-arrow)"/>`);
    const labelLines = [`${id} · ${flow.label[0]}`, ...flow.label.slice(1)];
    if (axis === 'h') {
      const gap = Math.abs(x2 - x1);
      labelLines.forEach((line, index) => {
        text((x1 + x2) / 2, y1 - 11 - (labelLines.length - 1 - index) * 21, line, 19, 400, 'middle', gap - 12);
      });
    } else {
      assert(side === 'left' || side === 'right', id);
      const center = (y1 + y2) / 2;
      labelLines.forEach((line, index) => {
        text(x1 + (side === 'left' ? -14 : 14), center - 7 + index * 23, line, 18, 400,
          side === 'left' ? 'end' : 'start', 285);
      });
    }
    out.push('</g>');
  }

  out.push('</svg>');
  return { svg: out.join('\n') + '\n', probes };
}

async function run() {
  const exports = Object.values(model.layouts).map(layout => ({ layout, ...createSvg(layout) }));
  for (const { probes } of exports) {
    for (const { value, font, maxWidth } of probes) {
      const sample = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="65"><text x="8" y="45" ${font}>${escapeText(value)}</text></svg>`);
      const { info } = await sharp(sample).trim().png().toBuffer({ resolveWithObject: true });
      assert(info.width <= maxWidth, `${value} / ${info.width} > ${maxWidth}`);
    }
  }
  for (const { layout, svg } of exports) {
    fs.writeFileSync(path.join(diagrams, 'svg', layout.file + '.svg'), svg);
    const info = await sharp(Buffer.from(svg), { density: 216 }).png()
      .toFile(path.join(diagrams, 'png', layout.file + '.png'));
    console.log(layout.file, info.width, info.height);
  }
}

run().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
