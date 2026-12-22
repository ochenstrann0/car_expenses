// Из корня проекта: node scripts/export_domain.cjs
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const sharp=require('sharp');
const root=path.join(__dirname,'..');
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
function csv(name) {
  const [header,...lines] = read('model/domain_'+name+'.csv').trim().split(/\r?\n/);
  const keys=header.split(',');
  return Object.fromEntries(lines.map(line=>{
    const row=line.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(s=>s.replace(/^"|"$/g,'').replaceAll('""','"'));
    assert.equal(row.length, keys.length);
    return [row[0],Object.fromEntries(keys.map((k,i)=>[k,row[i]]))];
  }));
}

const classes=csv('classes'),attrs=csv('attributes'),rels=csv('relations');
const layouts=JSON.parse(read('diagrams/src/10_entities.json'));
const ink='#152C42',blue='#254D70',copper='#934623',muted='#465C70';
function render({title,subtitle,size:[width,height],classes:boxes,edges,notes}){
  const out=[`<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"><title>${title}</title>
  <defs>
   <marker id="whole" viewBox="0 0 30 18" refX="0" refY="9" markerWidth="30" markerHeight="18" markerUnits="userSpaceOnUse" orient="auto"><path fill="${ink}" d="M0 9L15 0L30 9L15 18Z"/></marker>
   <marker id="base" viewBox="0 0 26 26" refX="25" refY="13" markerWidth="26" markerHeight="26" markerUnits="userSpaceOnUse" orient="auto"><path fill="white" stroke="${ink}" stroke-width="2" d="M1 1L25 13L1 25Z"/></marker>
  </defs><rect width="100%" height="100%" fill="white"/>`];
  function text(x,y,s,size=21,anchor='start',color=ink,bold=false,max=0,italic=false){
    out.push(`<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="Arial, sans-serif" font-size="${size}" font-style="${italic?'italic':'normal'}" font-weight="${bold?700:400}" fill="${color}" data-limit="${max}">${s}</text>`);
  }
  text(30,46,title,34,'start',ink,true); text(width-30,44,subtitle,23,'end',copper,true);
  out.push(`<path d="M30 70H${width-30}" stroke="#B5C4D0" stroke-width="2"/>`);
  for(const [id,[x,y,sel]] of Object.entries(boxes)){
    const c=classes[id],abs=c.kind==='Абстрактный класс';
    const rows=sel.length?sel.map(i=>attrs['DA'+String(i).padStart(3,'0')]):Object.values(attrs).filter(a=>a.classifier===id);
    const h=64+31*rows.length, color=['C08','C09'].includes(id)?'#804025':blue;
    out.push(`<g id="${id}"><rect x="${x}" y="${y}" width="380" height="${h}" fill="#FCFDFE" stroke="${color}" stroke-width="2"/><rect x="${x}" y="${y}" width="380" height="48" fill="${color}"/>`);
    text(x+190,y+32,c.name+(abs?' {abstract}':''),23,'middle','white',true,369,abs);
    rows.forEach((a,i)=>{
      assert.equal(a.classifier,id);
      const m=a.multiplicity==='1'?'':' ['+a.multiplicity+']';
      out.push(`<g id="${a.id}">`);
      text(x+15,y+78+i*31,(a.derived==='да'?'/':'')+a.name+': '+a.type+m,21,'start',ink,false,354);
      out.push('</g>');
    });
    out.push('</g>');
  }
  for(const [id,[pts,x,y]] of Object.entries(edges)){
    const r=rels[id],gen=r.relation==='Generalization',comp=r.relation==='Composition';
    const mark=gen?'marker-end="url(#base)"':comp?'marker-start="url(#whole)"':'';
    const d=pts.map(([u,v],i)=>(i?'L':'M')+u+' '+v).join('');
    out.push(`<g id="${id}" data-source="${r.source}" data-target="${r.target}"><path stroke="${ink}" stroke-width="2.4" fill="none" d="${d}" ${mark}/>`);
    if(!gen){
      const end=([u,v],[p,q],s,start)=>{
        const dx=Math.sign(p-u),dy=Math.sign(q-v),offset=start&&comp?38:9;
        if(dx)text(u+dx*offset,v+26,s,21,dx>0?'start':'end',copper,true);
        else text(u+13,v+dy*17+7,s,21,'start',copper,true);
      };
      end(pts[0],pts[1],r.source_end,true);end(pts.at(-1),pts.at(-2),r.target_end,false);
      const dx=pts.at(-1)[0]-pts[0][0],dy=pts.at(-1)[1]-pts[0][1];
      if(!dx)out.push(`<rect x="${x-113}" y="${y-22}" width="226" height="30" fill="white"/>`);
      const label=dx>0?r.label+' →':dx<0?'← '+r.label:r.label+(dy>0?' ↓':' ↑');
      text(x,y,label,21,'middle',ink,false,dx?Math.min(350,Math.abs(dx)-6):220);
    }
    out.push('</g>');
  }
  if(subtitle.startsWith("10.3")){
    for(const x of [30,610,1190]){
      out.push(`<rect x="${x-10}" y="912" width="392" height="139" fill="#fafbfc" stroke="#7991a7" stroke-width="1.5"/><path d="M${x-10} 964h392" stroke="#7991a7"/>`);
    }
  }
  notes.forEach(([x,y,s])=>text(x,y,s,21,'start',muted,s.startsWith('«')));
  return out.join('\n')+'\n</svg>\n';
}
async function run(){
  const measured=new Set();
  for(const [suffix,view] of Object.entries(layouts)){
    const svg=render(view);
    for(const [elem] of svg.matchAll(/<text [^>]+>[^<]+<\/text>/g)){
      const limit=Number(elem.match(/data-limit="(\d+)"/)[1]);
      if(!limit)continue;
      const probe=elem.replace(/ x="\d+" y="\d+" text-anchor="\w+"/,' x="5" y="46" text-anchor="start"').replace('fill="white"','fill="black"');
      if(measured.has(probe))continue;
      measured.add(probe);
      const buf=Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="900" height="74">${probe}</svg>`);
      const {info}=await sharp(buf).trim().png().toBuffer({resolveWithObject:true});
      assert(info.width<=limit,probe+' '+info.width);
    }
    const base='10_'+suffix;
    fs.writeFileSync(path.join(root,'diagrams/svg/'+base+'.svg'),svg);
    const info=await sharp(Buffer.from(svg),{density:suffix==='alternative'?144:216}).png().toFile(path.join(root,'diagrams/png/'+base+'.png'));
    console.log(base,info.width,info.height);
  }
}
run().catch(e=>{console.error(e);process.exitCode=1});
