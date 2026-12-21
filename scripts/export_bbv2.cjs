// node scripts/export_bbv2.cjs [--sketch]  (Node.js + sharp)
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const sharp = require('sharp');
const root = path.join(__dirname, '..', 'diagrams');
const sketch = process.argv.includes('--sketch');
const icons = {
  BusinessActor: '<circle cx="10" cy="4" r="3"/><path d="M10 7v9m-6-5h12m-6 5-5 5m5-5 5 5"/>',
  BusinessRole: '<rect x="1" y="5" width="21" height="12" rx="6"/><path d="M16 5c-2 2-2 10 0 12"/>',
  ApplicationComponent: '<path d="M5 6V2h15v19H5v-4m0-4v-3"/><path d="M1 6h9v4H1zm0 7h9v4H1z"/>'
};
const ink = '#152935', edge = '#355367';
const expand = label => label.split('/').map((x,i)=>i ? label[0]+x : x).join(' ');
const font = (size,bold) => `font-family="Arial, sans-serif" font-size="${size}" font-weight="${bold?700:400}"`;
const widths = new Map();
async function measure(value,size,bold) {
  const key = [value,size,bold].join('|');
  if (!widths.has(key)) {
    const test = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="70"><text x="5" y="45" ${font(size,bold)}>${value}</text></svg>`);
    const {info} = await sharp(test).trim().png().toBuffer({resolveWithObject:true});
    widths.set(key,info.width);
  }
  return widths.get(key);
}
async function render(index) {
  const file='08_bbv2_b0'+index;
  const {parent,columns,names,pairs}=JSON.parse(fs.readFileSync(path.join(root,'src',file+'.json'),'utf8'));
  const long=columns.length===4;
  const w=long?202:224, gap=long?224:255, pitch=w+gap;
  const W=(long?48:72)+w+pitch*(columns.length-1);
  const rows=Math.max(...columns.map(c=>c.length));
  const H=(sketch?190:148)*Math.max(3,rows)+168;
  const x0=24+pitch-24, x1=24+2*pitch+w+24;
  const top=116, end=H-24, area=end-top;
  const boxes={}, out=[`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-labelledby="title">`,
    `<title id="title">BBV 2 · ${parent} · ${names[parent]}</title>`,
    `<defs><marker id="arrow" viewBox="0 0 12 10" refX="12" refY="5" markerWidth="12" markerHeight="10" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0 12 5 0 10Z" fill="${edge}"/></marker></defs>`,
    `<rect width="${W}" height="${H}" fill="white"/><path d="M24 59H${W-24}" stroke="#c6d6de"/>`];
  function text(x,y,value,size,bold=false,anchor='middle') {
    out.push(`<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${ink}" ${font(size,bold)}>${value}</text>`);
  }
  text(24,41,'BBV 2 · '+names[parent],31,true,'start');
  text(W-24,40,'ArchiMate · Flow',20,false,'end');
  const children=columns[1].concat(columns[2]);
  function box(id,x,y,width,height,fill){
    const type=({A01:'BusinessActor',A02:'BusinessRole'})[id]||'ApplicationComponent';
    const extra=id===parent?' data-composition-parts="'+children.join(' ')+'"':'';
    out.push(`<g id="${id}" data-type="${type}"${extra}><rect x="${x}" y="${y}" width="${width}" height="${height}" fill="${fill}" stroke="${edge}" stroke-width="${id===parent?2:1.6}"/>`,
      `<g transform="translate(${x+width-35} ${y+10})" stroke="${ink}" stroke-width="1.6" fill="none">${icons[type]}</g>`);
  }
  box(parent,x0,72,x1-x0,H-82,'#edf8fc');
  text(x0+20,104,parent+' · '+names[parent],22,true,'start');
  out.push('</g>');
  for(const [col,ids] of columns.entries()){
    for(const [k,id] of ids.entries()){
      const x=24+pitch*col;
      let y=Math.round(top+area*k/ids.length+13), bottom=Math.round(top+area*(k+1)/ids.length-13);
      if(index===2 && id==='A03')y=boxes['B02.3'].y;
      if(index===4 && id==='B06')bottom=boxes['B04.2'].bottom;
      if(index===5 && col===2){
        if(!k) bottom=Math.round(top+area/3-13);
        else y=Math.round(top+area/3+13);
      }
      boxes[id]={x,y,bottom};
      const h=bottom-y;
      box(id,x,y,w,h,id==='A01'||id==='A02'?'#fff1be':children.includes(id)?'#bce6f6':'#d7eff8');
      const iface=({'B01.1':'IF01','B01.2':'IF02','B02.1':'IF03','B03.1':'IF04','B04.1':'IF05','B04.2':'IF05','B05.1':'IF06','B05.2':'IF06','B06.1':'IF07','A03':'IF08'})[id];
      text(x+13,y+26,iface?id+' · '+iface:id,18,true,'start');
      const lines=[];
      for(const token of names[id].split(' ')){
        if(lines.length && await measure(lines.at(-1)+' '+token,20,true)<w-18)lines[lines.length-1]+=' '+token;
        else lines.push(token);
      }
      for(const [j,l] of lines.entries()){
        assert(await measure(l,20,true)<w-14,l);
        const yy=Math.round(y+h/2+18+(j-(lines.length-1)/2)*25);
        assert(yy<bottom-7 && yy>y+45,id);
        text(x+w/2,yy,l,20,true);
      }
      out.push('</g>');
    }
  }
  for(const [a,b,f,r,title] of pairs){
    const left=boxes[a],right=boxes[b],x=left.x+w,z=right.x;
    const start=Math.max(left.y,right.y), finish=Math.min(left.bottom,right.bottom);
    const mid=Math.round((start+finish)/2),cx=(x+z)/2+(a.includes('.')?b.includes('.')?0:12:-12);
    const delta=sketch||f.includes('/')?46:33;
    assert(finish-start>delta*2+10);
    for(const [src,dst,label,u,v,y] of [[a,b,f,x,z,mid-delta],[b,a,r,z,x,mid+delta]]){
      out.push(`<g data-source="${src}" data-target="${dst}" data-flow-ids="${expand(label)}" data-relationship="Flow"><path d="M${u} ${y}L${v} ${y}" stroke="${edge}" stroke-width="2.2" stroke-dasharray="8 5" fill="none" marker-end="url(#arrow)"/></g>`);
    }
    const ids='→ '+f+'   ·   ← '+r;
    if(sketch || ids.length>21){
      text(cx,mid-10,f+' →',18,true);
      text(cx,mid+7,title,17);
      text(cx,mid+26,r+' ←',18,true);
    }else{
      assert(await measure(ids,18,true)<gap-30,ids);
      text(cx,mid-5,ids,18,true);
      text(cx,mid+18,title,19);
    }
    assert(await measure(title,19,false)<gap-30,title);
  }
  const svg=out.join('\n')+'\n</svg>\n';
  if(!sketch)fs.writeFileSync(path.join(root,'svg',file+'.svg'),svg);
  const target=sketch?path.join(process.env.PRE||'.',file+'_draft.png'):path.join(root,'png',file+'.png');
  const info=await sharp(Buffer.from(svg),{density:sketch?72:216}).png().toFile(target);
  console.log(file,info.width,info.height);
}
(async()=>{for(let i=1;i<=6;i++)await render(i)})().catch(err=>{console.error(err);process.exitCode=1});
