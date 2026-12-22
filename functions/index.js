// Сповіщення про замовлення в Telegram + онлайн-оплата LiqPay.
const {onDocumentCreated} = require("firebase-functions/v2/firestore");
const {onRequest} = require("firebase-functions/v2/https");
const {defineSecret} = require("firebase-functions/params");
const admin = require("firebase-admin");
const crypto = require("crypto");
admin.initializeApp();
const db = admin.firestore();
const REGION = "europe-west1";
const TG_TOKEN = defineSecret("TELEGRAM_TOKEN");
const TG_CHAT = defineSecret("TELEGRAM_CHAT_ID");
const LP_PUBLIC = defineSecret("LIQPAY_PUBLIC_KEY");
const LP_PRIVATE = defineSecret("LIQPAY_PRIVATE_KEY");

const sha1b64 = (s) => crypto.createHash("sha1").update(s).digest("base64");
const num = (id, o) => (o && o.num) || id.slice(0, 6).toUpperCase();
const host = (req) => req.get("x-forwarded-host") || req.hostname;

async function tg(text) {
  const r = await fetch(`https://api.telegram.org/bot${TG_TOKEN.value()}/sendMessage`, {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({chat_id: TG_CHAT.value().trim(), text, parse_mode: "HTML", disable_web_page_preview: true}),
  });
  if (!r.ok) console.error("Telegram:", r.status, await r.text());
}
const esc = (s) => String(s ?? "").replace(/[&<>]/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;"}[c]));

// 1. Нове замовлення -> повідомлення в Telegram
exports.onOrderCreated = onDocumentCreated({document: "orders/{id}", region: REGION, secrets: [TG_TOKEN, TG_CHAT]}, async (ev) => {
  const o = ev.data.data(), id = ev.params.id;
  const lines = (o.items || []).map((x) => `• ${esc(x.name)} × ${x.qty} = ${Math.round(x.price * x.qty * 100) / 100} грн`).join("\n");
  await tg(`🛒 <b>Нове замовлення №${num(id, o)}</b>\n\n👤 ${esc(o.name)}\n📞 ${esc(o.phone)}\n🚚 ${esc(o.delivery)}\n💳 ${esc(o.payment)}\n${o.comment ? "💬 " + esc(o.comment) + "\n" : ""}\n${lines}\n\n<b>Разом: ${o.total} грн</b>`);
});

// 2. Створення платежу LiqPay (викликається з сайту після оформлення замовлення). Суму беремо з бази, а не від покупця.
exports.liqpayCreate = onRequest({region: REGION, secrets: [LP_PUBLIC, LP_PRIVATE], cors: false}, async (req, res) => {
  try {
    if (req.method !== "POST") return res.status(405).end();
    const id = String((req.body || {}).id || "");
    if (!/^[A-Za-z0-9]{10,40}$/.test(id)) return res.status(400).end();
    const snap = await db.collection("orders").doc(id).get();
    if (!snap.exists) return res.status(404).end();
    const o = snap.data();
    if (o.paid || !(o.total > 0)) return res.status(400).end();
    const base = "https://" + host(req);
    const data = Buffer.from(JSON.stringify({
      version: 3, public_key: LP_PUBLIC.value(), action: "pay", amount: o.total, currency: "UAH",
      description: `Замовлення №${num(id, o)}, магазин Світлодар`, order_id: id, language: "uk",
      result_url: `${base}/order?id=${id}`, server_url: `${base}/api/liqpay-callback`,
    })).toString("base64");
    res.json({data, signature: sha1b64(LP_PRIVATE.value() + data + LP_PRIVATE.value())});
  } catch (e) { console.error(e); res.status(500).end(); }
});

// 3. Підтвердження оплати від LiqPay (server_url)
exports.liqpayCallback = onRequest({region: REGION, secrets: [LP_PRIVATE, TG_TOKEN, TG_CHAT]}, async (req, res) => {
  try {
    const {data, signature} = req.body || {};
    if (!data || !signature || sha1b64(LP_PRIVATE.value() + data + LP_PRIVATE.value()) !== signature) return res.status(403).end();
    const p = JSON.parse(Buffer.from(data, "base64").toString("utf8"));
    const ref = db.collection("orders").doc(String(p.order_id)), snap = await ref.get();
    if (!snap.exists) return res.status(404).end();
    const o = snap.data();
    const okAmount = Math.abs(Number(p.amount) - Number(o.total)) < 0.01;
    const patch = {liqpay: {status: p.status, id: p.payment_id || null, at: admin.firestore.FieldValue.serverTimestamp()}};
    if (p.status === "success" && okAmount && !o.paid) {
      patch.paid = true; patch.paidAt = admin.firestore.FieldValue.serverTimestamp();
      await tg(`✅ <b>Оплачено онлайн</b> замовлення №${num(snap.id, o)}: ${o.total} грн (${esc(o.name)}, ${esc(o.phone)})`);
    }
    await ref.update(patch);
    res.status(200).end("ok");
  } catch (e) { console.error(e); res.status(500).end(); }
});
