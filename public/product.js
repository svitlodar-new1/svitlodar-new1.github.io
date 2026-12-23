
import {db,fs,SHOP} from "/fb.js";
import {attachSuggest} from "/suggest.js";
let LOCAL={};try{LOCAL=await (await fetch("/img/list.json")).json()}catch{}
const $=i=>document.getElementById(i);
const cap=s=>s?s[0].toUpperCase()+s.slice(1):s;
const money=n=>n?Number(n).toLocaleString("uk-UA",{maximumFractionDigits:2})+" ₴":"Ціну уточнюйте";
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function toast(t){const e=$("toast");e.textContent=t;e.classList.add("on");clearTimeout(toast.t);toast.t=setTimeout(()=>e.classList.remove("on"),1800)}
const SITE=location.origin;
let cart={};try{cart=JSON.parse(localStorage.getItem("cart2")||"{}")}catch{}
function cnt(){const n=Object.values(cart).reduce((a,b)=>a+b,0);$("cc").textContent=n||"";$("cc").dataset.n=n}
let favs=new Set();try{favs=new Set(JSON.parse(localStorage.getItem("favs")||"[]"))}catch{}
function favCnt(){const f=$("fc");if(f)f.textContent=favs.size||""}favCnt();
function saveCart(){try{localStorage.setItem("cart2",JSON.stringify(cart))}catch{}cnt()}cnt();
$("cartBtn").onclick=()=>location.href="/?cart=1";$("favBtn").onclick=()=>location.href="/?fav=1";
$("sf").onsubmit=e=>{e.preventDefault();location.href="/?q="+encodeURIComponent($("q").value)};
attachSuggest($("q"),{items:()=>ALL,onAll:q=>{location.href="/?q="+encodeURIComponent(q)},
  photo:(x,v,box)=>{box.innerHTML=PLUG;const fn=s=>String(s).replace(/[^\p{L}\p{N}._-]/gu,"_");
    load(box,[...new Set([...[v.s,v.c].filter(Boolean).map(fn).map(n=>LOCAL[n]).filter(Boolean).map(f=>"/img/"+encodeURIComponent(f)),v.i,x.image,...sch(x,v)].filter(Boolean))],"")}});
$("fb2").onclick=()=>$("fab").classList.toggle("on");
const ST=SHOP.stores||{};
if(SHOP.tg)document.querySelectorAll('a[href^="https://t.me/"]').forEach(a=>a.href="https://t.me/"+SHOP.tg.replace(/^@/,""));
let P=null,D={},ALL=[],sel=null,qty=1;
const pd=$("pd");if(pd){try{const x=JSON.parse(pd.textContent);P=x.p;D=x.d||{}}catch{}}
const QV=new URLSearchParams(location.search).get("v");
const cur=()=>P.v.find(v=>v.c===sel)||P.v.find(v=>v.q>0)||P.v[0];
const pool=()=>{const i=P.v.filter(v=>v.q>0);return i.includes(cur())?i:P.v};
const optsNow=()=>{const vs=pool();return (P.opts||[]).filter(o=>new Set(vs.map(v=>(v.a||{})[o])).size>1)};
function choose(o,val){const c=cur(),op=optsNow(),cands=pool().filter(v=>(v.a||{})[o]===val);
  cands.sort((x,y)=>op.filter(k=>(y.a||{})[k]===(c.a||{})[k]).length-op.filter(k=>(x.a||{})[k]===(c.a||{})[k]).length);sel=cands[0].c}
const sch=(P,v)=>/schneider/i.test(P.brand||"")&&/^[A-Z0-9]{6,}$/i.test(v.s||"")?["_Image","","_IOP-def_WD20"].map(x=>"https://download.se.com/files?p_Doc_Ref="+encodeURIComponent(v.s)+x+"&p_File_Type=rendition_1500_jpg&default_image=DefaultProductImage.png"):[];
function imgs(v){const fn=s=>String(s).replace(/[^\p{L}\p{N}._-]/gu,"_");
  return [...new Set([...[v.s,v.c].filter(Boolean).map(fn).map(n=>LOCAL[n]).filter(Boolean).map(f=>"/img/"+encodeURIComponent(f)),v.i,P.image,...sch(P,v)].filter(Boolean))]}
function load(box,srcs,alt){(function t(k){if(k>=srcs.length)return;const i=document.createElement("img");i.alt=alt;i.style.opacity=0;
  i.onload=()=>{if(/download\.se\.com/.test(i.src)&&i.naturalWidth<=201){i.onerror();return}box.querySelector("svg")?.remove();i.style.opacity=1};i.onerror=()=>{i.remove();t(k+1)};i.src=srcs[k];box.append(i)})(0)}
const PLUG='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4"/></svg>';
function specRows(v){const rows=[],seen=new Set();
  const add=(k,x)=>{if(!x)return;const key=k.toLowerCase();if(seen.has(key))return;seen.add(key);rows.push([k,x])};
  add("Бренд",P.brand);add("Категорія",P.category);
  Object.entries(v.a||{}).forEach(([k,x])=>{if(x&&x!=="Не вказано")add(k,cap(x))});
  (D.cs||[]).forEach(([k,x])=>add(k,x));
  const vd=(D.vs||{})[v.c]||{};(vd.sp||[]).forEach(([k,x])=>add(k,x));
  add("Артикул",v.s);add("Штрихкод",vd.b);add("Одиниця виміру",vd.u);return rows}
const descOf=v=>P.desc||D.d||`${P.name} — ${(P.category||"").toLowerCase()}${P.brand?" "+P.brand:""}. Купуйте в магазині «Світлодар» у Луцьку: самовивіз з Київського майдану, 3 або доставка Новою поштою по Україні.`;
function ld(v){const vs=pool(),ps=vs.map(x=>x.p).filter(Boolean),vd=(D.vs||{})[v.c]||{};
  const av=x=>x.q>0?"https://schema.org/InStock":x.q===0?"https://schema.org/OutOfStock":"https://schema.org/PreOrder";
  const o={"@context":"https://schema.org","@type":"Product",name:P.name,description:descOf(v),sku:v.s||v.c,category:P.category,url:SITE+"/p/"+(P.u||P.id)};
  const im=imgs(v)[0];if(im)o.image=im.startsWith("http")?im:SITE+im;if(P.brand)o.brand={"@type":"Brand",name:P.brand};
  if(vd.b&&/^\d{8,14}$/.test(vd.b))o["gtin"+(vd.b.length===13?"13":vd.b.length===8?"8":"")]=vd.b;
  const sl={"@type":"Organization",name:"Світлодар"};
  if(vs.length>1&&ps.length>1)o.offers={"@type":"AggregateOffer",priceCurrency:"UAH",lowPrice:Math.min(...ps),highPrice:Math.max(...ps),offerCount:vs.length,availability:av(vs.find(x=>x.q>0)||v),seller:sl};
  else if(v.p)o.offers={"@type":"Offer",priceCurrency:"UAH",price:v.p,availability:av(v),url:o.url,itemCondition:"https://schema.org/NewCondition",seller:sl};
  return o}
function draw(){
  const v=cur(),pg=$("pg");pg.textContent="";const box=el("div","pp");
  const gal=el("div","gal");gal.innerHTML=PLUG;load(gal,imgs(v),P.name);
  const r=el("div");r.append(el("div","meta",[P.brand,v.s&&("Арт. "+v.s)].filter(Boolean).join(" · ")),el("h1",null,P.name));
  optsNow().forEach(o=>{let vals=[...new Set(pool().map(x=>(x.a||{})[o]).filter(Boolean))];
    if(vals.every(x=>/^\d/.test(x)))vals.sort((a,b)=>parseFloat(a.replace(",","."))-parseFloat(b.replace(",","."))||a.localeCompare(b,"uk"));
    const w=el("label","opt",o),s=document.createElement("select");vals.forEach(x=>{const op=el("option",null,cap(x));op.value=x;s.append(op)});
    s.value=(v.a||{})[o]||vals[0];s.onchange=()=>{choose(o,s.value);qty=1;draw()};w.append(s);r.append(w)});
  r.append(el("div","price",money(v.p)));
  const tot={};Object.entries(v.l||{}).forEach(([k,n])=>{if(n>0){const nm=ST[k]||k;tot[nm]=(tot[nm]||0)+n}});const where=Object.values(tot).reduce((a,n)=>a+n,0);
  const sk=el("div","stk",v.q===null||v.q===undefined?"Під замовлення":v.q>0?"В наявності"+(where?" · "+where+" шт":""):"Немає в наявності");
  sk.style.color=v.q>0?"var(--ok)":v.q===0?"var(--no)":"var(--mut)";r.append(sk);
  if(v.q!==0){const b=el("div","buy"),q=el("div","qty"),m=el("button",null,"−"),pl=el("button",null,"+"),n=el("input","qi"),mx=v.q>0?v.q:Infinity;
    m.type=pl.type="button";m.setAttribute("aria-label","Менше");pl.setAttribute("aria-label","Більше");
    n.type="text";n.inputMode="numeric";n.maxLength=5;n.value=qty;n.setAttribute("aria-label","Кількість");
    const setQ=x=>{x=parseInt(x,10);if(!x||x<1)x=1;if(x>mx){x=mx;toast("Доступно лише "+mx+" шт")}qty=x;n.value=x};
    n.oninput=()=>{n.value=n.value.replace(/\D/g,"")};n.onchange=()=>setQ(n.value);n.onfocus=()=>n.select();n.onkeydown=ev=>{if(ev.key==="Enter"){ev.preventDefault();n.blur()}};
    m.onclick=()=>setQ(qty-1);pl.onclick=()=>setQ(qty+1);q.append(m,n,pl);
    const go=el("button","p go","У кошик");go.onclick=()=>{setQ(n.value);cart[v.c]=Math.min((cart[v.c]||0)+qty,mx);saveCart();toast("Додано в кошик · "+qty+" шт");go.textContent="Перейти до кошика →";go.onclick=()=>location.href="/?cart=1"};
    b.append(q,go);r.append(b)}
  const HT='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-7-4.5-9.5-9A5.5 5.5 0 0 1 12 6a5.5 5.5 0 0 1 9.5 6c-2.5 4.5-9.5 9-9.5 9z"/></svg>';
  const fb=el("button","favb"+(favs.has(P.id)?" on":""));fb.type="button";fb.setAttribute("aria-pressed",favs.has(P.id));
  const fbs=()=>{fb.innerHTML=HT+"<span>"+(favs.has(P.id)?"В обраному":"В обране")+"</span>";fb.classList.toggle("on",favs.has(P.id));fb.setAttribute("aria-pressed",favs.has(P.id))};fbs();
  fb.onclick=()=>{favs.has(P.id)?favs.delete(P.id):favs.add(P.id);try{localStorage.setItem("favs",JSON.stringify([...favs]))}catch{}favCnt();fbs();toast(favs.has(P.id)?"Додано в обране":"Прибрано з обраного")};
  r.append(fb);
  r.append(Object.assign(el("div","tel"),{innerHTML:'Потрібна консультація? <a href="tel:+380979627914">097 962 79 14</a> · Київський майдан 3, Луцьк'}));
  box.append(gal,r);pg.append(box);
  const d=el("section","sec");d.append(el("h2",null,"Опис"),el("p",null,descOf(v)));pg.append(d);
  const rows=specRows(v);if(rows.length){const s=el("section","sec"),t=el("table","spec");s.append(el("h2",null,"Характеристики"));
    rows.forEach(([k,x])=>{const tr=el("tr");tr.append(el("td",null,k),el("td",null,x));t.append(tr)});s.append(t);pg.append(s)}
  document.title=P.name+(v.s?" "+v.s:"")+" — купити в Луцьку | Світлодар";
  const u=new URL(location.href);u.searchParams.set("v",v.c);history.replaceState(null,"",u);
  $("ld").textContent=JSON.stringify(ld(v));
  const cr=$("cr");cr.textContent="";const a1=el("a",null,"Головна");a1.href="/";cr.append(a1," › ");
  if(P.category){const a2=el("a",null,P.category);a2.href="/?c="+encodeURIComponent(P.category);cr.append(a2," › ")}cr.append(P.name);
  drawRel()}
function drawRel(){const box=$("rel");box.textContent="";if(!ALL.length)return;
  const l=ALL.filter(x=>x.id!==P.id&&x.category===P.category&&(x.v||[]).some(v=>v.q>0)).sort((a,b)=>(b.brand===P.brand)-(a.brand===P.brand)).slice(0,6);
  if(!l.length)return;const s=el("section","sec");s.append(el("h2",null,"Схожі товари"));const g=el("div","rel");
  l.forEach(x=>{const v=x.v.find(y=>y.q>0)||x.v[0],a=el("a");a.href="/p/"+(x.u||x.id)+"?v="+encodeURIComponent(v.c);
    const t=el("div","t");t.innerHTML=PLUG;const sv=[...new Set([...[v.s,v.c].filter(Boolean).map(n=>"/img/"+encodeURIComponent(String(n).replace(/[^\p{L}\p{N}._-]/gu,"_"))+".jpg"),v.i,x.image].filter(Boolean))];
    const f=(k)=>{if(k>=sv.length)return;const i=document.createElement("img");i.alt="";i.loading="lazy";i.style.opacity=0;i.onload=()=>{t.querySelector("svg")?.remove();i.style.opacity=1};i.onerror=()=>{i.remove();f(k+1)};i.src=sv[k];t.append(i)};f(0);
    const d=el("div","d");d.append(el("b",null,x.name),el("em",null,money(v.p)));a.append(t,d);g.append(a)});
  s.append(g);box.append(s)}
async function catalog(){let c=null;try{c=JSON.parse(localStorage.getItem("cat2")||"null")}catch{}
  try{const m=await fs.getDoc(fs.doc(db,"catalog","meta"));
    if(m.exists()&&(!c||c.version!==m.data().version)){const parts=await Promise.all(Array.from({length:m.data().parts},(_,i)=>fs.getDoc(fs.doc(db,"catalog","c"+i))));
      c={version:m.data().version,items:parts.flatMap(d=>d.exists()?d.data().items:[])};try{localStorage.setItem("cat2",JSON.stringify(c))}catch{}}}catch{}
  return (c&&c.items)||[]}
const findQ=q=>{const v=q&&P.v.find(v=>v.c===q||(v.c2||[]).includes(q));return v?v.c:null};
function start(){const qc=findQ(QV);if(qc)sel=qc;draw()}
if(P)start();
ALL=await catalog();
if(P){const live=ALL.find(x=>x.id===P.id);if(live){P=live;if(!P.v.some(v=>v.c===sel))sel=null;if(!sel){const qc=findQ(QV);if(qc)sel=qc}draw()}else drawRel()}
else{const slug=new URLSearchParams(location.search).get("s")||decodeURIComponent(location.pathname.replace(/\/+$/,"").split("/").pop());
  P=ALL.find(x=>x.u===slug||x.id===slug);
  if(!P){try{P=(await (await fetch("/products.json")).json()).find(x=>x.u===slug||x.id===slug)}catch{}}
  if(!P)$("pg").innerHTML='<div class="sec"><h2>Товар не знайдено</h2><p>Можливо, його вже немає в каталозі. <a href="/" style="color:var(--ac);font-weight:700">Перейти до каталогу →</a></p></div>';
  else{try{D=(await (await fetch("/details.json")).json())[P.id]||{}}catch{}start()}}
