export function nz(s){return String(s).toLowerCase().replace(/ё/g,"е").replace(/[иыї]/g,"і").replace(/э/g,"е").replace(/[ъь'’ʼ`]/g,"").replace(/[aceopxyi]/g,c=>({a:"а",c:"с",e:"е",o:"о",p:"р",x:"х",y:"у",i:"і"})[c])}
export function stem(w){return w.length>=8?w.slice(0,-2):w.length>=5?w.slice(0,-1):w}
export var SYN={};[["асфора","asfora"],["шнейдер","schneider"],["шнайдер","schneider"],["легран","legrand"],["хагер","hager"],["чинт","chint"],["чінт","chint"],["видекс","videx"],["відекс","videx"],["делюкс","delux"],["делюкс","delux"],["осрам","osram"],["филипс","philips"],["філіпс","philips"],["ледванс","ledvance"],["феррон","feron"],["ферон","feron"],["автомат","автоматичний","вимикач"],["вимикач","выключатель"],["выключатель","вимикач"],["светильник","світильник"],["светильники","світильник"],["лампочка","лампа"],["лампочки","лампа"],["лед","led"],["led","лед"],["провод","провід","кабель"],["провід","кабель"],["удлинитель","подовжувач"],["щиток","щит"],["розетка","розетк"],["рубильник","роз'єднувач"],["узо","дифзахист"],["дифавтомат","диф"],["прожектор","світлодіодний прожектор"],["фонарь","ліхтар"],["фонарик","ліхтар"],["ліхтарик","ліхтар"],["гирлянда","гірлянд"],["гирлянды","гірлянд"],["батарейка","батарейк"],["батарейки","елемент живлення"],["переноска","подовжувач"],["тройник","трійник"],["патрон","цоколь"]].forEach(a=>{SYN[nz(a[0])]=a.slice(1)});
export function alts(w){const n=nz(w);return [stem(n),...(SYN[n]||[]).map(x=>stem(nz(x)))]}
const money=n=>n?Number(n).toLocaleString("uk-UA",{maximumFractionDigits:2})+" ₴":"Ціну уточнюйте";
function hay(p){return p._s||(p._s=nz([p.name,p.brand,p.category,...(p.v||[]).flatMap(v=>[v.c,v.s,...Object.values(v.a||{})])].join(" ")))}
// Підказки під рядком пошуку: фото, назва з підсвіткою, ціна, клавіатура (↑ ↓ Enter Esc)
export function attachSuggest(input,o){
  const wrap=input.parentElement,dd=document.createElement("div");dd.className="sg";dd.id="sg"+Math.random().toString(36).slice(2,7);dd.setAttribute("role","listbox");dd.hidden=true;wrap.append(dd);
  input.setAttribute("role","combobox");input.setAttribute("aria-expanded","false");input.setAttribute("aria-controls",dd.id);input.setAttribute("aria-autocomplete","list");input.autocomplete="off";
  let rows=[],act=-1,total=0;
  const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
  const close=()=>{dd.hidden=true;input.setAttribute("aria-expanded","false");act=-1};
  const cur=p=>(p.v||[]).find(v=>v.q>0)||(p.v||[])[0]||{};
  function find(q){
    const ws=q.split(/\s+/).filter(Boolean),al=ws.map(alts),qn=nz(q),res=[];
    for(const p of o.items()){
      if(!(p.v||[]).length)continue;
      const h=hay(p);if(!al.every(a=>a.some(x=>h.includes(x))))continue;
      const nm=nz(p.name||"");let sc=0;
      if((p.v||[]).some(v=>nz(v.s||"")===qn||nz(v.c||"")===qn))sc+=100;
      if(nm.startsWith(qn))sc+=50;else if(nm.includes(qn))sc+=30;
      al.forEach(a=>{if(a.some(x=>nm.split(/[\s,()\/-]+/).some(w=>w.startsWith(x))))sc+=8;else if(a.some(x=>nm.includes(x)))sc+=3});
      if((p.v||[]).some(v=>v.q>0))sc+=5;
      res.push([sc,p])}
    res.sort((a,b)=>b[0]-a[0]);total=res.length;return res.slice(0,o.max||7).map(r=>r[1])}
  function mark(box,text,q){
    const ws=[...new Set(q.split(/\s+/).filter(w=>w.length>1).map(w=>w.toLowerCase()))].sort((a,b)=>b.length-a.length);
    if(!ws.length){box.textContent=text;return}
    const rx=new RegExp("("+ws.map(w=>w.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")).join("|")+")","gi");let last=0,m;
    while((m=rx.exec(text))){if(m.index>last)box.append(text.slice(last,m.index));const b=el("mark",null,m[0]);box.append(b);last=m.index+m[0].length;if(!m[0].length)rx.lastIndex++}
    box.append(text.slice(last))}
  function draw(){
    const q=input.value.trim();
    if(q.length<2){close();return}
    const l=find(q);dd.textContent="";rows=[];act=-1;
    if(!l.length){const n=el("div","sgn","Нічого не знайдено за «"+q+"». Спробуйте інше слово або артикул.");dd.append(n);dd.hidden=false;input.setAttribute("aria-expanded","true");return}
    l.forEach((p,i)=>{
      const v=cur(p),a=el("a","sgi");a.href="/p/"+(p.u||p.id)+"?v="+encodeURIComponent(v.c||"");a.setAttribute("role","option");a.id=dd.id+"-"+i;
      const t=el("span","sgt");o.photo(p,v,t);
      const d=el("span","sgd"),n=el("b","sgn1");mark(n,p.name||"",q);
      d.append(n,el("small",null,[p.brand,v.s&&("Арт. "+v.s),p.category].filter(Boolean).join(" · ")));
      const pr=el("span","sgp");pr.append(el("em",null,money(v.p)),el("small",null,v.q>0?"В наявності":"Немає"));pr.lastChild.style.color=v.q>0?"var(--ok)":"var(--mut)";
      a.append(t,d,pr);a.onmousemove=()=>setAct(i);dd.append(a);rows.push(a)});
    const all=el("button","sga","Показати всі результати"+(total>l.length?" ("+total+")":""));all.type="button";
    all.onclick=()=>{close();if(o.onAll)o.onAll(q)};dd.append(all);rows.push(all);
    dd.hidden=false;input.setAttribute("aria-expanded","true")}
  function setAct(i){rows.forEach((r,k)=>r.classList.toggle("on",k===i));act=i;if(rows[i]){input.setAttribute("aria-activedescendant",rows[i].id||"");rows[i].scrollIntoView({block:"nearest"})}}
  let tm;input.addEventListener("input",()=>{clearTimeout(tm);tm=setTimeout(draw,120)});
  input.addEventListener("focus",()=>{if(input.value.trim().length>=2)draw()});
  input.addEventListener("keydown",e=>{
    if(dd.hidden){if(e.key==="ArrowDown"&&input.value.trim().length>=2){draw();e.preventDefault()}return}
    if(e.key==="ArrowDown"){setAct((act+1)%rows.length);e.preventDefault()}
    else if(e.key==="ArrowUp"){setAct((act-1+rows.length)%rows.length);e.preventDefault()}
    else if(e.key==="Escape"){close()}
    else if(e.key==="Enter"){if(act>=0){e.preventDefault();rows[act].click()}else{close();if(o.onAll&&o.enterAll)o.onAll(input.value.trim())}}});
  document.addEventListener("pointerdown",e=>{if(!wrap.contains(e.target))close()});
  return {close,redraw:draw}}
