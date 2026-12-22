// Из корня: node scripts/export_states.cjs
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),sharp=require('sharp');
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


const states=csv('states'),trans=csv('transitions');
const views=JSON.parse(read('diagrams/src/11_states.json'));
const pad=x=>String(x).padStart(2,'0');
const ink='#152C42',blue='#254D70',copper='#853F23',muted='#465C70';
const probes=new Map();
function make(name,{title,scope,states:boxes,dots,edges,footer,groups}){
 const alt=name.endsWith('_alt');
 const parts=[`<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1030" viewBox="0 0 1600 1030" role="img"><title>${title}</title>
 <defs><marker id="arrow" markerUnits="userSpaceOnUse" markerWidth="22" markerHeight="22" refX="19" refY="11" orient="auto" viewBox="0 0 22 22"><path d="M2 2L19 11L2 20" fill="none" stroke="${ink}" stroke-width="3"/></marker></defs>
 <rect width="1600" height="1030" fill="white"/><path d="M36 71H1564 M36 916H1564" stroke="#bbc9d3" stroke-width="2"/>`];
 function label(x,y,s,size=22,bold=false,color=ink,anchor='middle',max=0){
  if(!s)return;
  const font=`font-family="Arial, sans-serif" font-size="${size}" font-weight="${bold?700:400}"`;
  if(max)probes.set(font+'|'+s,{font,s,max});
  parts.push(`<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${color}" ${font}>${s}</text>`);
 }
 label(38,48,title,36,true,ink,'start');
 label(1562,45,(alt?'Эскиз Б   /   ':'')+scope,23,true,copper,'end');
 for(const [id,[x,y,w,h,t]] of Object.entries(groups)){
   parts.push(`<rect id="${id}" x="${x}" y="${y}" width="${w}" height="${h}" rx="28" fill="${id==='pending'?'#f2f6fa':'#fff'}" stroke="#69849a" stroke-width="2"/>`);
   label(x+(alt?28:w-28),y+41,t,23,true,muted,alt?'start':'end');
 }
 for(const [n,[x,y,w,h,...lines]] of Object.entries(boxes)){
   const id='ST'+pad(n),title=states[id].name;
   const dark=[3,5,7,11,14,15].includes(+n);
   const color=dark?copper:blue;
   parts.push(`<g id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="28" fill="${dark?'#fff5ee':'#edf5fb'}" stroke="${color}" stroke-width="3"/>`);
   label(x+w/2,y+(lines.length?45:h/2+9),title,27,true,color,'middle',w-26);
   if(lines.length){
    parts.push(`<path d="M${x} ${y+68}h${w}" stroke="${color}" stroke-width="1.8"/>`);
    const space=Math.min(60,(h-86)/lines.length);
    lines.forEach((s,i)=>label(x+25,Math.round(y+76+space*(i+0.5)+8),s,22,false,ink,'start',w-45));
   }
   parts.push('</g>');
 }
 for(const [x,y] of dots)parts.push(`<circle cx="${x}" cy="${y}" r="13" fill="${ink}"/>`);
 for(const [ids,pts,[x,y,...lines]] of edges){
   if(!['root','nested'].includes(ids))for(const id of ids.split(' '))assert(trans['TR'+pad(id)]);
   const d=pts.map(([u,v],i)=>(i?'L':'M')+u+' '+v).join('');
   parts.push(`<path data-steps="${ids}" d="${d}" stroke="${ink}" stroke-width="2.7" fill="none" marker-end="url(#arrow)"/>`);
   lines.forEach((s,i)=>label(x,y+i*30,s,22,!i&&s[0]!=='/',i?muted:ink));
 }
 footer.forEach((s,i)=>label(38,958+i*36,s,22,false,muted,'start',1522));
 return parts.join('\n')+'\n</svg>\n';
}
async function run(){
 const sheets=Object.entries(views).map(([k,v])=>[k,make(k,v)]);
 for(const {font,s,max} of probes.values()){
  const b=Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="75"><text x="5" y="46" ${font}>${s}</text></svg>`);
  const {info}=await sharp(b).trim().png().toBuffer({resolveWithObject:true});
  assert(info.width<=max,s+' '+info.width+' > '+max);
 }
 for(const [k,s] of sheets){
  const n='11_'+k;
  fs.writeFileSync(path.join(root,'diagrams/svg/'+n+'.svg'),s);
  const info=await sharp(Buffer.from(s),{density:216}).png().toFile(path.join(root,'diagrams/png/'+n+'.png'));
  console.log(n,info.width,info.height);
 }
}
run().catch(e=>{console.error(e);process.exitCode=1});
