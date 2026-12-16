// Contact form for Shumaar: feedback, data-error reports and enquiries.
// Each message is saved in D1 (table `contact`) and emailed to the owner through Cloudflare Email Routing
// (binding CONTACT_MAIL; the destination address must be verified in Email Routing).
// Spam controls: a hidden honeypot field, a minimum time on the form, a per-visitor daily limit (KV),
// and Cloudflare Turnstile when TURNSTILE_SECRET is set.
import { EmailMessage } from "cloudflare:email";

const TYPES = { feedback: "Feedback or idea", error: "Data error", request: "Data or topic request", enquiry: "Partnership or media enquiry", other: "Other" };
const clip = (s, n) => String(s == null ? "" : s).replace(/\r/g, "").trim().slice(0, n);
const one = (s, n) => clip(s, n).replace(/\s+/g, " ");
const okEmail = (e) => /^[^\s@<>"]+@[^\s@<>"]+\.[a-z]{2,}$/i.test(e);

let READY = false;
async function ready(db) {
  if (READY) return;
  await db.batch([
    db.prepare("CREATE TABLE IF NOT EXISTS contact (ts INTEGER, day TEXT, type TEXT, name TEXT, email TEXT, msg TEXT, ctx TEXT, mailed INTEGER)"),
    db.prepare("CREATE INDEX IF NOT EXISTS contact_day ON contact(day)"),
  ]);
  READY = true;
}

function mime(from, to, replyTo, subject, text) {
  const enc = (s) => "=?UTF-8?B?" + btoa(unescape(encodeURIComponent(s))) + "?=";
  const id = "<" + crypto.randomUUID() + "@" + from.split("@")[1] + ">";
  const body = btoa(unescape(encodeURIComponent(text))).replace(/.{76}/g, "$&\r\n");
  return [
    `From: ${enc("Shumaar contact form")} <${from}>`,
    `To: <${to}>`,
    ...(replyTo ? [`Reply-To: <${replyTo}>`] : []),
    `Subject: ${enc(subject)}`,
    `Message-ID: ${id}`,
    `Date: ${new Date().toUTCString()}`,
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=UTF-8",
    "Content-Transfer-Encoding: base64",
    "",
    body,
  ].join("\r\n");
}

export async function handleContact(req, env, ctx, json, cors) {
  if (req.method !== "POST") return json({ code: "not_found" }, 404, cors);
  let o = {};
  try { o = await req.json(); } catch (e) {}
  // Bots fill the hidden field or submit instantly: pretend success, keep nothing.
  if (o.website || (+o.t && +o.t < 3000)) return json({ ok: true }, 200, cors);
  const type = TYPES[o.type] ? o.type : "other";
  const msg = clip(o.msg, 4000), name = one(o.name, 80), email = one(o.email, 120);
  if (msg.length < 5) return json({ code: "too_short" }, 400, cors);
  if (email && !okEmail(email)) return json({ code: "bad_email" }, 400, cors);
  const c = o.ctx || {};
  const context = { view: one(c.view, 40), item: one(c.item, 160), q: one(c.q, 300), url: one(c.url, 300) };

  if (env.TURNSTILE_SECRET) {
    const fd = new FormData();
    fd.append("secret", env.TURNSTILE_SECRET); fd.append("response", String(o.ts || ""));
    fd.append("remoteip", req.headers.get("cf-connecting-ip") || "");
    const v = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: fd }).then((r) => r.json()).catch(() => ({}));
    if (!v.success) return json({ code: "verify_failed" }, 400, cors);
  }
  if (env.ASK_KV) {
    const ip = req.headers.get("cf-connecting-ip") || "anon", key = `c:${new Date().toISOString().slice(0, 10)}:${ip}`;
    const n = +(await env.ASK_KV.get(key)) || 0;
    if (n >= +(env.CONTACT_PER_DAY || 5)) return json({ code: "daily_limit" }, 429, cors);
    ctx.waitUntil(env.ASK_KV.put(key, String(n + 1), { expirationTtl: 60 * 60 * 26 }));
  }

  let mailed = 0;
  if (env.CONTACT_MAIL && env.CONTACT_TO && env.CONTACT_FROM) {
    const subject = `[Shumaar] ${TYPES[type]}${context.item ? ": " + context.item : ""}`.slice(0, 140);
    const text = [
      `Type: ${TYPES[type]}`,
      `From: ${name || "(no name)"}${email ? " <" + email + ">" : " (no email given)"}`,
      context.item ? `About: ${context.item}` : "",
      context.view ? `Section: ${context.view}` : "",
      context.q ? `Last question asked: ${context.q}` : "",
      context.url ? `Page: ${context.url}` : "",
      "",
      msg,
      "",
      email ? "Reply to this email to answer them directly." : "They left no email, so no reply is possible.",
    ].filter((l, i, a) => l !== "" || a[i - 1] !== "").join("\n");
    try {
      await env.CONTACT_MAIL.send(new EmailMessage(env.CONTACT_FROM, env.CONTACT_TO, mime(env.CONTACT_FROM, env.CONTACT_TO, email || "", subject, text)));
      mailed = 1;
    } catch (e) { console.log("contact mail error", e.message); }
  }
  if (env.DB) {
    try {
      await ready(env.DB);
      await env.DB.prepare("INSERT INTO contact VALUES (?,?,?,?,?,?,?,?)").bind(Date.now(), new Date().toISOString().slice(0, 10), type, name, email, msg, JSON.stringify(context), mailed).run();
    } catch (e) { console.log("contact db error", e.message); if (!mailed) return json({ code: "store_failed" }, 502, cors); }
  } else if (!mailed) return json({ code: "unavailable" }, 503, cors);
  return json({ ok: true }, 200, cors);
}

export async function contactRows(db, since) {
  await ready(db);
  return (await db.prepare("SELECT day, type, name, email, msg, ctx, mailed FROM contact WHERE day>=? ORDER BY ts DESC LIMIT 200").bind(since).all()).results || [];
}
export { TYPES };
