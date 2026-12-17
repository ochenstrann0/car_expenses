// Из корня проекта запустить node scripts/export_quality.cjs
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const sharp = require('sharp');
const base = path.join(__dirname, '..', 'diagrams');
const { root, branches } = JSON.parse(fs.readFileSync(path.join(base, 'src/07_quality.json'), 'utf8'));
const escapeText = s => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const width = 1310, row = 56, gap = 16, margin = 16;
const count = branches.reduce((n, [, , items]) => n + Object.keys(items).length, 0);
const height = count * row + gap * (branches.length - 1) + margin * 2;
const out = [`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="title">
<title id="title">Требования к качеству системы учёта расходов на автомобиль</title>`];
function rect(x,y,w,h,fill,r=8) {
  out.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`);
}
const probes = [];
function label(x,cy,s,size,weight,color,available) {
  const attrs = `font-family="Arial, sans-serif" font-weight="${weight}" font-size="${size}"`;
  out.push(`<text x="${x}" y="${cy+size*0.34}" ${attrs} fill="${color}">${escapeText(s)}</text>`);
  probes.push({attrs,s,available});
}
function fork(x,y,end,ys) {
  const mid=(x+end)/2;
  const d=[`M${x} ${y} H${mid}`,`M${mid} ${ys[0]} V${ys.at(-1)}`,...ys.map(v=>`M${mid} ${v} H${end}`)];
  out.push(`<path d="${d.join(' ')}" fill="none" stroke="#52758d" stroke-width="2.5"/>`);
}
rect(0,0,width,height,'white',0);
const centers=[];
let top=margin;
for (const [id,name,items] of branches) {
  const ys=Object.keys(items).map((_,i)=>top+(i+0.5)*row);
  const c=(ys[0]+ys.at(-1))/2;
  centers.push(c);
  out.push(`<g id="${id}">`);
  fork(618,c,664,ys);
  rect(298,c-25,320,50,'#dbeaf6');
  label(313,c,id,20,700,'#22578a',49);
  label(370,c,name,21,700,'#163a56',242);
  Object.entries(items).forEach(([key,s],i)=>{
    assert.equal(key,id+'.'+(i+1));
    out.push(`<g id="${key}">`);
    rect(664,ys[i]-24,630,48,'#f1f5f7');
    label(680,ys[i],key,19,700,'#14645f',62);
    label(754,ys[i],s,21,400,'#122e43',530);
    out.push('</g>');
  });
  out.push('</g>');
  top+=ys.length*row+gap;
}
const cy=height/2;
fork(248,cy,298,centers);
rect(16,cy-76,232,152,'#153858',12);
root.forEach((s,i)=>label(33,cy+(i-1)*33,s,24,700,'white',200));
out.push('</svg>');
async function render() {
  // Измеряем фактический растр надписей с текущими шрифтами до записи файлов.
  for (const {attrs,s,available} of probes) {
    const test=Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="80"><text x="10" y="46" ${attrs}>${escapeText(s)}</text></svg>`);
    const {info}=await sharp(test).trim().png().toBuffer({resolveWithObject:true});
    assert(info.width<=available && info.height<=30, s+' / '+info.width+' > '+available);
  }
  const svg=out.join('\n')+'\n';
  for(const dir of ['svg','png']) fs.mkdirSync(path.join(base,dir),{recursive:true});
  fs.writeFileSync(path.join(base,'svg/07_quality.svg'),svg);
  const info=await sharp(Buffer.from(svg),{density:216}).png().toFile(path.join(base,'png/07_quality.png'));
  console.log(count, 'листьев, надписей', probes.length, 'PNG', info.width, info.height);
}
render().catch(e=>{ console.error(e);process.exitCode=1; });
