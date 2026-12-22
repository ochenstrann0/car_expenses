const sharp=require("sharp");
(async()=>{
 for(const id of process.argv.slice(2)){
  await sharp("diagrams/svg/"+id+".svg",{density:180}).png().toFile("diagrams/png/"+id+".png");
 }
})().catch(err=>{ console.error(err); process.exitCode=1; });
