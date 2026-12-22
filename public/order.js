import {db,fs} from "/fb.js";
const $=i=>document.getElementById(i);
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
const money=n=>Number(n||0).toLocaleString("uk-UA",{maximumFractionDigits:2})+" ₴";
const ST={new:["Прийнято","Ми отримали замовлення й скоро зателефонуємо для підтвердження."],processed:["В обробці","Менеджер опрацьовує замовлення та збирає товар."],
  shipped:["Відправлено","Замовлення передано в доставку або чекає на вас у магазині."],done:["Виконано","Замовлення виконано. Дякуємо, що обрали Світлодар!"],cancelled:["Скасовано","Замовлення скасовано. Якщо це помилка, зателефонуйте нам."]};
const STEPS=["new","processed","shipped","done"];
async function show(id,box){
  try{const d=await fs.getDoc(fs.doc(db,"orders",id));
    if(!d.exists()){box.append(el("div","sec","Замовлення не знайдено."));return}
    const o=d.data(),st=ST[o.status]||ST.new,c=el("section","sec");
    c.append(el("h2",null,"Замовлення №"+(o.num||id.slice(0,6).toUpperCase())));
    const b=el("div","stk",st[0]);b.style.cssText="font-size:20px;color:"+(o.status==="cancelled"?"var(--no)":"var(--ok)");c.append(b,el("p",null,st[1]));if(o.paid){const pb=el("div","stk","✔ Оплачено онлайн");pb.style.cssText="color:var(--ok);margin:8px 0";c.append(pb)}
    const i=STEPS.indexOf(o.status);if(i>=0){const bar=el("div");bar.style.cssText="display:flex;gap:6px;margin:14px 0";STEPS.forEach((s,k)=>{const x=el("div");x.style.cssText="flex:1;height:8px;border-radius:99px;background:"+(k<=i?"linear-gradient(90deg,var(--ac2),var(--ac))":"var(--bd)");x.title=ST[s][0];bar.append(x)});c.append(bar)}
    const t=el("table","spec");const add=(k,v)=>{if(!v)return;const tr=el("tr");tr.append(el("td",null,k),el("td",null,v));t.append(tr)};
    add("Дата",o.createdAt?o.createdAt.toDate().toLocaleString("uk-UA"):"");add("Доставка",o.delivery);add("Оплата",o.payment);
    (o.items||[]).forEach(x=>add(x.name,x.qty+" × "+money(x.price)));add("Разом",money(o.total));c.append(t);
    if(o.ttn){const l=el("p",null,"Накладна Нової пошти: ");const a=el("a",null,o.ttn);a.href="https://novaposhta.ua/tracking/?cargo_number="+o.ttn;a.target="_blank";a.rel="noopener";a.style.cssText="color:var(--ac);font-weight:700";l.append(a);c.append(l)}
    box.append(c)
  }catch(e){box.append(el("div","sec","Не вдалося завантажити. Перевірте посилання або зателефонуйте: 097 962 79 14."))}}
const box=$("ord"),id=new URLSearchParams(location.search).get("id");
if(id)await show(id,box);
else{let m=[];try{m=JSON.parse(localStorage.getItem("myorders")||"[]")}catch{}
  if(!m.length)box.append(Object.assign(el("div","sec"),{innerHTML:"<h2>Мої замовлення</h2><p>На цьому пристрої замовлень ще немає. Статус можна відкрити за посиланням із повідомлення після оформлення.</p>"}));
  for(const x of m)await show(x,box)}
