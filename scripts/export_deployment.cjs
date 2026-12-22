// Из корня: node scripts/export_deployment.cjs [--alternative]
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const sharp = require('sharp');
const root = path.join(__dirname, '..');
const read = p => fs.readFileSync(path.join(root,p),'utf8');
const alt = process.argv.includes('--alternative');
const {nodes, paths, captions, legend, size:[width,height]} = JSON.parse(read('diagrams/src/09_deployment.json'));
// CSV uses escaped double quotes and no multiline values.
function csv(name) {
  const [header,...lines] = read('model/deployment_'+name+'.csv').trim().split(/\r?\n/);
  const keys=header.split(',');
  return Object.fromEntries(lines.map(line=>{
    const row=line.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(s=>s.replace(/^"|"$/g,'').replaceAll('""','"'));
    assert.equal(row.length, keys.length);
    return [row[0],Object.fromEntries(keys.map((k,i)=>[k,row[i]]))];
  }));
}
const registry=csv('nodes'), links=csv('links');
if(alt) {
  for(const key of ['N04','SW07','AR07']) {
    const b=nodes[key].box;
    b[0]=width-b[0]-b[2];
  }
  for(const key of ['L15','L16','L17'])for(const pt of paths[key]) pt[0]=width-pt[0];
  for(const c of captions.slice(-2)){
    c[0]=width-c[0];
    for(let i=2;i<c.length;i++)c[i]=c[i].replace(/[←→]/g,v=>v==='←'?'→':'←');
  }
}
const ink='#152935', edge='#355367', green='#256149';
const icons={
  Device:'<rect x="1" y="2" width="21" height="14" rx="1"/><path d="M11 16v4m-6 0h12"/>',
  Node:'<path d="M1 6h16v16H1zM1 6l5-5h16v16l-5 5M17 6l5-5"/>',
  SystemSoftware:'<circle cx="9" cy="13" r="8"/><path d="M5 6a8 8 0 1 1 11 11"/>',
  Artifact:'<path d="M3 1h11l6 6v15H3zM14 1v6h6"/>',
  ApplicationComponent:'<path d="M5 6V2h15v19H5v-4m0-4v-3"/><path d="M1 6h9v4H1zm0 7h9v4H1z"/>'
};
const fill={Device:'#d3ecd8',Node:'#e9f6ec',SystemSoftware:'#c3e6ce',Artifact:'#fbfff8',ApplicationComponent:'#c8ebf9'};
const out=[`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="title">`,
  '<title id="title">Развёртывание пилотной версии системы учёта расходов</title>',
  `<defs><marker id="arrow" viewBox="0 0 13 10" refX="13" refY="5" markerWidth="13" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0 13 5 0 10Z" fill="${edge}"/></marker></defs>`,
  '<rect width="100%" height="100%" fill="white"/><path d="M22 61H1546" stroke="#c6d6de"/>'];
const probes=[];
function text(x,y,value,size,max,bold=false,anchor='middle',color=ink){
  const font=`font-family="Arial, sans-serif" font-size="${size}" font-weight="${bold?700:400}"`;
  const escaped=value.replaceAll('&','&amp;').replaceAll('<','&lt;');
  probes.push({font,escaped,max});
  out.push(`<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${color}" ${font}>${escaped}</text>`);
}
text(22,42,'Развёртывание системы учёта расходов',32,1010,true,'start');
text(1546,40,'Пилотная версия   /   ArchiMate',20,430,false,'end');
for(const [id,{box:[x,y,w,h],notes}] of Object.entries(nodes)){
  const {type,parent,relation,label}=registry[id];
  const color=id==='A03'?edge:green;
  out.push(`<g id="${id}" data-type="${type}" data-parent="${parent}" data-relation="${relation}"><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill[type]}" stroke="${color}" stroke-width="${type==='Node'?2.4:1.55}"/>`,
    `<g transform="translate(${x+w-34} ${y+10})" stroke="${color}" stroke-width="1.7" fill="none">${icons[type]}</g>`);
  if(type==='Artifact'){
    if(h<70)text(x+9,y+39,label,18,w-46,true,'start');
    else{
      text(x+12,y+25,id,17,w-55,true,'start',color);
      text(x+w/2,y+h/2+6,label,20,w-10,true);
      text(x+w/2,y+h/2+31,notes[0],18,w-10);
    }
  }else if(id==='A03'){
    text(x+14,y+30,'A03 · IF08',19,w-62,true,'start');
    ['Собственный','сервис','уведомлений'].forEach((v,i)=>text(x+w/2,y+131+i*26,v,22,w-20,true));
    notes.forEach((v,i)=>text(x+w/2,y+244+i*27,v,19,w-18));
  }else{
    text(x+13,y+29,label,20,w-53,true,'start');
    if(id==='SW03')notes.forEach((v,i)=>text(x+w/2,y+111+i*27,v,19,w-16));
    if(id==='N03')text(x+w-56,y+29,'N03 · серверная среда',18,300,false,'end',color);
    if(id==='SW03')text(x+w/2,y+h-38,'HTTPS',20,w-24,true);
  }
  out.push('</g>');
}
for(const [id,pts] of Object.entries(paths)){
  const {source,target}=links[id];
  const d=pts.map(([x,y],i)=>(i?'L':'M')+x+' '+y).join('');
  out.push(`<path id="${id}" data-relationship="Flow" data-source="${source}" data-target="${target}" d="${d}" fill="none" stroke="${edge}" stroke-width="2.2" stroke-dasharray="8 5" marker-end="url(#arrow)"/>`);
}
for(const [x,y,...values] of captions)values.forEach((v,i)=>text(x,y+i*23,v,18,x===813?90:168,!i));
const margin=alt?1160:22;
out.push(`<path d="M${margin} 634h384" stroke="#a1bdb5" stroke-width="2"/>`);
legend.forEach((v,i)=>text(margin,674+i*37,v,i?18:22,402,!i,'start'));
out.push('</svg>');
async function exportDiagram(){
  const failures=[];
  for(const {font,escaped,max} of probes){
    const sample=Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="70"><text x="5" y="45" ${font}>${escaped}</text></svg>`);
    const {info}=await sharp(sample).trim().png().toBuffer({resolveWithObject:true});
    if(info.width>max)failures.push([escaped,info.width,max]);
  }
  assert(!failures.length,JSON.stringify(failures));
  const svg=out.join('\n')+'\n';
  const base='09_deployment'+(alt?'_alternative':'');
  fs.writeFileSync(path.join(root,'diagrams/svg/'+base+'.svg'),svg);
  const info=await sharp(Buffer.from(svg),{density:216}).png().toFile(path.join(root,'diagrams/png/'+base+'.png'));
  console.log(base,info.width,info.height);
}
exportDiagram().catch(error=>{console.error(error);process.exitCode=1});
