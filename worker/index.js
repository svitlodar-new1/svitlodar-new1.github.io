// Cloudflare Worker: серверна частина для Нової пошти (створення накладних із адмінки).
// Працює лише для маршрутів /api/*, усе інше віддають статичні файли сайту.
// Секрет NP_API_KEY задається в Cloudflare: Workers → svitlodar → Settings → Variables and Secrets (тип Secret).
const PROJECT = "svitlodar-new1";
const ADMIN_EMAIL = "svitlodarlutsk@gmail.com";
const NP_URL = "https://api.novaposhta.ua/v2.0/json/";
const JWK_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com";

const json = (o, s = 200) => new Response(JSON.stringify(o), {status: s, headers: {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"}});
const b64 = (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
const dec = (s) => JSON.parse(new TextDecoder().decode(b64(s)));
let jwks = null, jwksAt = 0;

// Перевірка Firebase ID-токена (RS256) і того, що це адміністратор магазину
export async function verifyAdmin(token, now = Date.now(), fetcher = fetch) {
  const [h, p, sig] = String(token || "").split(".");
  if (!h || !p || !sig) throw new Error("no token");
  const head = dec(h), pay = dec(p);
  if (head.alg !== "RS256") throw new Error("alg");
  if (!jwks || now - jwksAt > 36e5) { jwks = (await (await fetcher(JWK_URL)).json()).keys; jwksAt = now; }
  const jwk = jwks.find((k) => k.kid === head.kid);
  if (!jwk) throw new Error("kid");
  const key = await crypto.subtle.importKey("jwk", jwk, {name: "RSASSA-PKCS1-v1_5", hash: "SHA-256"}, false, ["verify"]);
  const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, b64(sig), new TextEncoder().encode(h + "." + p));
  if (!ok) throw new Error("signature");
  const t = Math.floor(now / 1000);
  if (pay.aud !== PROJECT || pay.iss !== "https://securetoken.google.com/" + PROJECT || pay.exp < t || pay.iat > t + 300) throw new Error("claims");
  if (pay.email !== ADMIN_EMAIL || pay.email_verified !== true) throw new Error("not admin");
  return pay;
}

async function np(env, fetcher, modelName, calledMethod, methodProperties = {}) {
  const r = await fetcher(NP_URL, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({apiKey: env.NP_API_KEY, modelName, calledMethod, methodProperties})});
  const j = await r.json();
  if (!j.success) throw new Error((j.errors && j.errors.join("; ")) || (j.errorCodes && j.errorCodes.join(", ")) || "Помилка Нової пошти");
  return j;
}

const phone380 = (t) => { const d = String(t || "").replace(/\D/g, ""); return d.length === 10 ? "38" + d : d.length === 12 ? d : d; };
const kyivDate = (now) => new Intl.DateTimeFormat("uk-UA", {timeZone: "Europe/Kyiv", day: "2-digit", month: "2-digit", year: "numeric"}).format(new Date(now)).replace(/\//g, ".");

// Дані відправника: контрагент, контактні особи та відділення у вказаному місті
async function setup(env, f, body) {
  const cp = (await np(env, f, "Counterparty", "getCounterparties", {CounterpartyProperty: "Sender", Page: "1"})).data || [];
  if (!cp.length) throw new Error("У кабінеті Нової пошти немає відправника (контрагента). Створіть його в кабінеті.");
  const c = cp.find((x) => x.Ref === body.counterparty) || cp[0];
  const counterparties = cp.map((x) => ({ref: x.Ref, name: x.Description}));
  const contacts = ((await np(env, f, "Counterparty", "getCounterpartyContactPersons", {Ref: c.Ref, Page: "1"})).data || [])
    .map((x) => ({ref: x.Ref, name: x.Description, phone: x.Phones}));
  const city = String(body.city || "Луцьк").trim();
  const ws = ((await np(env, f, "Address", "getWarehouses", {CityName: city, Limit: "500", Language: "UA"})).data || [])
    .map((w) => ({ref: w.Ref, cityRef: w.CityRef, name: w.Description, kind: w.TypeOfWarehouse}));
  return {counterparty: {ref: c.Ref, name: c.Description}, counterparties, contacts, warehouses: ws};
}

// Знаходить місто й відділення одержувача за текстом із замовлення
async function resolveRecipient(env, f, delivery) {
  const [method, cityRaw, addr] = String(delivery).split(" | ").map((s) => s.trim());
  if (!/^Нова пошта: у (відділення|поштомат)/i.test(method || "")) throw new Error("Автоматично накладні створюються лише для доставки «Нова пошта: у відділення» і «у поштомат». Для кур’єра або іншої служби створіть накладну в кабінеті НП.");
  if (!cityRaw || !addr) throw new Error("У замовленні немає міста або відділення.");
  const m = cityRaw.match(/^(.*?)\s*\((.*)\)\s*$/), city = (m ? m[1] : cityRaw).trim(), hint = (m ? m[2] : "").toLowerCase();
  const st = (await np(env, f, "Address", "searchSettlements", {CityName: city, Limit: "10", Page: "1"})).data || [];
  let list = (st[0] && st[0].Addresses) || [];
  list = list.filter((a) => String(a.MainDescription || "").toLowerCase() === city.toLowerCase()).concat(list);
  if (hint) { const h = list.filter((a) => `${a.Area} ${a.Region}`.toLowerCase().split(/[\s,.]+/).some((w) => w.length > 3 && hint.includes(w.slice(0, 5)))); if (h.length) list = h; }
  if (!list.length) throw new Error(`Не знайшла населений пункт «${cityRaw}» у Нової пошти.`);
  const num = (addr.match(/(?:№|N|No)\s*(\d+)/i) || addr.match(/^\D*?(\d+)/) || [])[1];
  const wantPost = /поштомат/i.test(method) || /^поштомат/i.test(addr);
  const norm = (s) => String(s).replace(/[\s"«»“”]+/g, " ").trim().toLowerCase();
  const isPost = (x) => /поштомат/i.test(x.Description || "") || x.TypeOfWarehouse === "f9316480-5f2d-425d-bc2c-ac7cd29decf0";
  const streetTokens = norm(addr.split(": ").slice(1).join(": ") || addr).split(/[\s,.]+/).filter((t) => t.length > 2);
  for (const a of list.slice(0, 3)) {
    let ws = [];
    // спершу вузький пошук за номером, потім посторінково (великі міста мають понад 500 точок)
    if (num) ws = (await np(env, f, "Address", "getWarehouses", {SettlementRef: a.Ref, FindByString: num, Limit: "200", Language: "UA"})).data || [];
    const pool = (arr) => arr.filter((x) => isPost(x) === wantPost);
    const pick = (arr) => {
      const p = pool(arr);
      const exact = p.find((x) => norm(x.Description) === norm(addr)) || arr.find((x) => norm(x.Description) === norm(addr));
      if (exact) return exact;
      const byNum = num ? p.filter((x) => String(x.Number) === num) : [];
      if (byNum.length === 1) return byNum[0];
      if (byNum.length > 1) { // однаковий номер у різних точках: обираємо за вулицею
        const sc = byNum.map((x) => [streetTokens.filter((t) => norm(x.Description + " " + (x.ShortAddress || "")).includes(t)).length, x]).sort((m, n) => n[0] - m[0]);
        if (sc[0][0] > 0 && (!sc[1] || sc[0][0] > sc[1][0])) return sc[0][1];
      }
      return null;
    };
    let w = pick(ws);
    if (!w) {
      for (let page = 1; page <= 6 && !w; page++) {
        const chunk = (await np(env, f, "Address", "getWarehouses", {SettlementRef: a.Ref, Limit: "500", Page: String(page), Language: "UA"})).data || [];
        if (!chunk.length) break;
        w = pick(chunk);
      }
    }
    if (w) return {cityRef: w.CityRef, warehouseRef: w.Ref, warehouse: w.Description, city: w.CityDescription};
  }
  throw new Error(`Не знайшла відділення «${addr}» у місті «${cityRaw}». Перевірте адресу в замовленні.`);
}

async function createTTN(env, f, body, now) {
  const {order, sender, params = {}, recipient = {}} = body;
  if (!order || !sender || !sender.counterparty || !sender.contact || !sender.warehouse || !sender.cityRef) throw new Error("Не налаштовані дані відправника (розділ «Нова пошта» в адмінці).");
  const rcp = await resolveRecipient(env, f, order.delivery);
  const last = String(recipient.last || "").trim(), first = String(recipient.first || "").trim();
  if (!last || !first) throw new Error("Вкажіть прізвище й ім’я одержувача.");
  const rphone = phone380(recipient.phone || order.phone);
  const c = (await np(env, f, "Counterparty", "save", {FirstName: first, MiddleName: String(recipient.middle || "").trim(), LastName: last, Phone: rphone, Email: "", CounterpartyType: "PrivatePerson", CounterpartyProperty: "Recipient"})).data[0];
  const cperson = c.ContactPerson && c.ContactPerson.data && c.ContactPerson.data[0];
  if (!cperson) throw new Error("Нова пошта не створила контактну особу одержувача.");
  const total = Math.max(1, Math.round(Number(params.cost || order.total) || 1));
  const doc = {
    PayerType: params.payer === "Sender" ? "Sender" : "Recipient", PaymentMethod: "Cash", DateTime: kyivDate(now), CargoType: "Cargo",
    Weight: String(params.weight || 1), VolumeGeneral: String(params.volume || 0.004), SeatsAmount: String(params.seats || 1),
    Description: String(params.description || "Електротовари").slice(0, 100), Cost: String(total), ServiceType: "WarehouseWarehouse",
    CitySender: sender.cityRef, Sender: sender.counterparty, SenderAddress: sender.warehouse, ContactSender: sender.contact, SendersPhone: phone380(sender.phone),
    CityRecipient: rcp.cityRef, Recipient: c.Ref, RecipientAddress: rcp.warehouseRef, ContactRecipient: cperson.Ref, RecipientsPhone: rphone,
  };
  if (params.cod) doc.BackwardDeliveryData = [{PayerType: "Recipient", CargoType: "Money", RedeliveryString: String(Math.round(Number(params.codSum || order.total)))}];
  const r = (await np(env, f, "InternetDocument", "save", doc)).data[0];
  return {ttn: r.IntDocNumber, ref: r.Ref, cost: r.CostOnSite, date: r.EstimatedDeliveryDate, warehouse: rcp.warehouse, city: rcp.city};
}

export async function handle(req, env, f = fetch, now = Date.now()) {
  const url = new URL(req.url);
  if (!url.pathname.startsWith("/api/np/")) return json({error: "not found"}, 404);
  if (req.method !== "POST") return json({error: "method"}, 405);
  try { await verifyAdmin((req.headers.get("Authorization") || "").replace(/^Bearer /, ""), now, f); }
  catch { return json({error: "Немає доступу: увійдіть в адмінку як власник."}, 401); }
  if (!env.NP_API_KEY) return json({error: "Не додано секрет NP_API_KEY у Cloudflare."}, 500);
  let body; try { body = await req.json(); } catch { return json({error: "bad json"}, 400); }
  try {
    if (url.pathname === "/api/np/setup") return json(await setup(env, f, body));
    if (url.pathname === "/api/np/ttn") return json(await createTTN(env, f, body, now));
    return json({error: "not found"}, 404);
  } catch (e) { return json({error: String(e.message || e)}, 400); }
}

export default {
  async fetch(req, env) {
    if (new URL(req.url).pathname.startsWith("/api/")) return handle(req, env);
    return env.ASSETS.fetch(req);
  },
};
