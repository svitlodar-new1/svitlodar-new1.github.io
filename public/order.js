import {db,fs} from "/fb.js";
const $=i=>document.getElementById(i);
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
const money=n=>Number(n||0).toLocaleString("uk-UA",{maximumFractionDigits:2})+" ₴";
const CHECK='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
const TXT={
  new:"Ми отримали замовлення й скоро зателефонуємо для підтвердження.",
  processed:"Менеджер опрацьовує замовлення та збирає товари.",
  shipped:"Замовлення передано в доставку або чекає на вас у магазині.",
  shippedPickup:"Замовлення зібране й чекає на вас у магазині: Луцьк, Київський майдан 3.",
  done:"Замовлення виконано. Дякуємо, що обрали Світлодар!",
  cancelled:"Замовлення скасовано. Якщо це помилка, зателефонуйте нам."};
const STEPS=["new","processed","shipped","done"];
function labels(o){const pick=/самовивіз/i.test(o.delivery||"");return{new:"Прийнято",processed:"Збираємо",shipped:pick?"Готово до видачі":"Відправлено",done:"Виконано",cancelled:"Скасовано",_t:pick?TXT.shippedPickup:TXT.shipped}}
function fmt(o,id,c){
  c.textContent="";const L=labels(o),st=STEPS.includes(o.status)||o.status==="cancelled"?o.status:"new",i=STEPS.indexOf(st);
  const hd=el("div","oh"),h=el("h2",null,"Замовлення №"+(o.num||id.slice(0,6).toUpperCase()));
  const pill=el("span","opill "+st,L[st]);hd.append(h,pill);c.append(hd);
  if(o.createdAt&&o.createdAt.toDate)c.append(el("div","odt",o.createdAt.toDate().toLocaleString("uk-UA",{dateStyle:"long",timeStyle:"short"})));
  if(st==="cancelled")c.append(el("div","ocx",TXT.cancelled));
  else{
    const tl=el("ol","otl");tl.setAttribute("aria-label","Етапи замовлення");
    STEPS.forEach((s,k)=>{const li=el("li",k<i?"sdn":k===i?"scur":"");if(k===i)li.setAttribute("aria-current","step");const dot=el("span","dot");if(k<=i)dot.innerHTML=CHECK;li.append(dot,el("span","lb",L[s]));tl.append(li)});
    c.append(tl,el("p","otx",st==="shipped"?L._t:TXT[st]))}
  if(o.paid)c.append(Object.assign(el("div","opaid"),{textContent:"✔ Оплачено онлайн"}));
  if(o.ttn){const b=el("div","ottn");b.append(el("span",null,"Накладна Нової пошти: "),el("b",null,o.ttn));const a=el("a","p obtn","Відстежити посилку");a.href="https://novaposhta.ua/tracking/?cargo_number="+o.ttn;a.target="_blank";a.rel="noopener";b.append(a);c.append(b)}
  const ls=el("div","oit");(o.items||[]).forEach(x=>{const r=el("div","oi");r.append(el("span","on",x.name),el("span","oq",x.qty+" × "+money(x.price)),el("b",null,money(x.price*x.qty)));ls.append(r)});
  const tot=el("div","oi ot");tot.append(el("span","on","Разом"),el("b",null,money(o.total)));ls.append(tot);c.append(ls);
  const inf=el("dl","oinf");[["Доставка",o.delivery],["Оплата",o.payment],["Коментар",o.comment]].forEach(([k,v])=>{if(v){inf.append(el("dt",null,k),el("dd",null,v))}});c.append(inf);
  c.append(Object.assign(el("div","ohelp"),{innerHTML:'Питання щодо замовлення? Зателефонуйте <a href="tel:+380979627914">097 962 79 14</a> · Пн–Пт 9:00–18:00'}))}
function fail(box,t){box.append(Object.assign(el("section","sec"),{textContent:t||"Не вдалося завантажити. Перевірте посилання або зателефонуйте: 097 962 79 14."}))}
function show(id,box,live){
  const c=el("section","sec ost");box.append(c);c.append(el("div","msg","Завантаження…"));
  const ref=fs.doc(db,"orders",id);
  const ok=d=>{if(!d.exists()){c.textContent="Замовлення не знайдено.";return}fmt(d.data(),id,c)};
  const err=()=>{c.textContent="Не вдалося завантажити замовлення. Перевірте посилання або зателефонуйте: 097 962 79 14."};
  if(live&&fs.onSnapshot){try{fs.onSnapshot(ref,ok,err);return}catch{}}
  return fs.getDoc(ref).then(ok,err)}
const box=$("ord"),id=new URLSearchParams(location.search).get("id");
if(id)show(id,box,true);
else{let m=[];try{m=JSON.parse(localStorage.getItem("myorders")||"[]")}catch{}
  if(!m.length)box.append(Object.assign(el("div","sec"),{innerHTML:"<h2>Мої замовлення</h2><p>На цьому пристрої замовлень ще немає. Статус можна відкрити за посиланням із повідомлення про замовлення або зателефонувати нам: <a href=\"tel:+380979627914\" style=\"color:var(--ac);font-weight:700\">097 962 79 14</a>.</p><p><a class=\"p obtn\" href=\"/\">До каталогу</a></p>"}));
  else{box.append(el("h1","oh1","Мої замовлення"));await Promise.all(m.slice(0,10).map((x,k)=>show(x,box,k===0)))}}
