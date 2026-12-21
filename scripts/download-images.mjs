// Завантажує фото товарів до public/img і створює products.local.json з локальними шляхами.
// Запуск (Node 18+):  node scripts/download-images.mjs
import {readFile,writeFile,mkdir,access} from "node:fs/promises";
import {createHash} from "node:crypto";
const items=JSON.parse(await readFile("products.json","utf8"));
await mkdir("public/img",{recursive:true});
const ok=p=>access(p).then(()=>true,()=>false);
const urls=new Map();
for(const p of items){for(const o of [p,...p.v]){const u=o===p?o.image:o.i;if(/^https?:\/\//.test(u||""))urls.set(u,null)}}
const list=[...urls.keys()];let i=0,done=0,fail=0;
async function worker(){
  while(i<list.length){
    const u=list[i++];
    const ext=(u.split("?")[0].match(/\.(jpe?g|png|webp|gif)$/i)||[".jpg"])[0].toLowerCase();
    const name=createHash("md5").update(u).digest("hex").slice(0,12)+ext,path="public/img/"+name;
    try{
      if(!await ok(path)){const r=await fetch(u);if(!r.ok)throw new Error(r.status);await writeFile(path,Buffer.from(await r.arrayBuffer()))}
      urls.set(u,"/img/"+name);done++;
    }catch(e){fail++;console.log("Не вдалося:",u,e.message)}
    if((done+fail)%25===0)console.log(`${done+fail}/${list.length}`);
  }
}
await Promise.all([1,2,3,4].map(worker));
for(const p of items){if(urls.get(p.image))p.image=urls.get(p.image);for(const v of p.v)if(urls.get(v.i))v.i=urls.get(v.i)}
await writeFile("products.local.json",JSON.stringify(items));
console.log(`Готово. Завантажено ${done}, помилок ${fail}. Файл: products.local.json`);
