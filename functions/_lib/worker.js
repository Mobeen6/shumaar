// Shumaar Ask: a small Cloudflare Worker that answers free-text questions with Claude,
// using only Shumaar's own data. Three cost controls are built in:
//   1. Claude Haiku (cheapest model), short answers, at most 4 tool rounds.
//   2. Answers saved in KV under a word-signature key ("literacy in Lahore?" = "lahore literacy"),
//      so repeat and reworded questions cost nothing. They are kept for CACHE_TTL seconds (default 3 days).
//   3. Prompt caching: the instructions + data catalog (~7k tokens) are cached by
//      Anthropic and billed at a tenth of the normal input price on reuse.
// Plus limits: PER_IP_DAY questions per visitor per day and DAILY_CAP questions in total.
import AskCore from "./askcore.js";
import BUNDLE from "./askdata.json";
import { makeDataApi } from "./dataapi.js";
import { logQuestion, logFeedback, statsPage } from "./log.js";
import { handleContact, contactRows, TYPES } from "./contact.js";
const DATA = makeDataApi(BUNDLE);

const CATALOG = AskCore.catalog(BUNDLE);
const TOOLS = AskCore.tools(BUNDLE);
const API_TOOLS = TOOLS.map((t) => ({ name: t.name, description: t.description, input_schema: t.inputSchema }));
const SYSTEM = [
  { type: "text", text: AskCore.RULES },
  // Breakpoint here caches tools + rules + catalog together for an hour.
  { type: "text", text: "Data catalog (ids you can pass to the tools):\n" + CATALOG, cache_control: { type: "ephemeral", ttl: "1h" } },
];

const json = (body, status, cors) => new Response(JSON.stringify(body), { status: status || 200, headers: { "content-type": "application/json; charset=utf-8", ...cors } });
const normQ = (q) => AskCore.norm(q).replace(/\s+/g, " ").trim();
const VER = String(BUNDLE.built || "v").replace(/[^0-9a-z]/gi, "").slice(0, 16);
// Answers are kept for CACHE_TTL seconds (default 3 days), not tied to the data version: the data snapshot now rebuilds
// whenever any figure changes, which would otherwise wipe every saved answer several times a week.
const cacheKey = (q) => "a3:" + (AskCore.sig(q) || normQ(q));
const today = () => new Date().toISOString().slice(0, 10);

async function bump(kv, key, limit) {
  // KV is eventually consistent, so this is a soft limit (good enough to stop runaway costs).
  const n = +(await kv.get(key)) || 0;
  if (n >= limit) return false;
  await kv.put(key, String(n + 1), { expirationTtl: 60 * 60 * 26 });
  return true;
}

async function callClaude(env, messages, final) {
  const r = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "x-api-key": env.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json" },
    body: JSON.stringify({
      model: env.MODEL || "claude-haiku-5-5",
      max_tokens: +(env.MAX_TOKENS || 1500),
      system: SYSTEM,
      tools: API_TOOLS,
      messages,
      ...(final ? { tool_choice: { type: "none" } } : {}),
      cache_control: { type: "ephemeral" }, // automatic caching of the growing tool conversation
    }),
  });
  if (!r.ok) {
    const t = await r.text(); let type = ""; try { type = JSON.parse(t).error.type; } catch (e) {}
    throw Object.assign(new Error("anthropic " + r.status + " " + t.slice(0, 300)), { code: r.status === 429 ? "rate_limited" : "upstream_error", status: r.status, type });
  }
  return r.json();
}

async function answer(env, q) {
  const messages = [{ role: "user", content: "Question: " + q }];
  const usage = { in: 0, out: 0, cache_read: 0, cache_write: 0 };
  for (let round = 0; round < 5; round++) {
    const res = await callClaude(env, messages, round === 4);
    const u = res.usage || {};
    usage.in += u.input_tokens || 0; usage.out += u.output_tokens || 0;
    usage.cache_read += u.cache_read_input_tokens || 0; usage.cache_write += u.cache_creation_input_tokens || 0;
    const uses = (res.content || []).filter((c) => c.type === "tool_use");
    const text = (res.content || []).filter((c) => c.type === "text").map((c) => c.text).join("\n").trim();
    usage.stops = (usage.stops || "") + (res.stop_reason || "?")[0];
    if (res.stop_reason !== "tool_use" || !uses.length || round === 4) {
      // Empty or cut-off reply: ask once more for a written answer, with tools switched off.
      if ((!text || res.stop_reason === "max_tokens") && !usage.retried) {
        usage.retried = true;
        if (res.content && res.content.length && !uses.length) messages.push({ role: "assistant", content: res.content });
        else if (uses.length) { messages.push({ role: "assistant", content: res.content }); messages.push({ role: "user", content: uses.map((tu) => ({ type: "tool_result", tool_use_id: tu.id, content: "Not run: answer now with what you have." })).concat([{ type: "text", text: "Write the answer now." }]) }); }
        if (!uses.length) messages.push({ role: "user", content: text ? "Your answer was cut off. Write the complete answer again, shorter." : "Write the answer now, in short paragraphs, from the tool results above." });
        const fin = await callClaude(env, messages, true);
        const t2 = (fin.content || []).filter((c) => c.type === "text").map((c) => c.text).join("\n").trim();
        usage.stops += "|" + (fin.stop_reason || "?")[0];
        return { text: t2 || text, usage };
      }
      return { text, usage };
    }
    messages.push({ role: "assistant", content: res.content });
    const results = uses.map((tu) => {
        const t = TOOLS.find((x) => x.name === tu.name);
        let out, isErr = false;
        try { out = t ? t.run(tu.input || {}) : "Unknown tool"; } catch (e) { out = "Error: " + e.message; isErr = true; }
        return { type: "tool_result", tool_use_id: tu.id, content: typeof out === "string" ? out : JSON.stringify(out), ...(isErr ? { is_error: true } : {}) };
      });
    if (round === 3) results.push({ type: "text", text: "Answer now with what you have." });
    messages.push({ role: "user", content: results });
  }
}

export default {
  async fetch(req, env, ctx) {
    const origin = req.headers.get("origin") || "";
    const allowed = (env.ALLOWED_ORIGIN || "*").split(",").map((s) => s.trim());
    const cors = {
      "access-control-allow-origin": allowed.includes("*") ? "*" : allowed.includes(origin) ? origin : allowed[0],
      "access-control-allow-methods": "POST, OPTIONS",
      "access-control-allow-headers": "content-type, x-prewarm",
      vary: "origin",
    };
    const url = new URL(req.url);
    // Public data API: GET /api/v1/... (Pages) or /v1/... (Worker). Open to every origin, cached at the edge.
    const m = url.pathname.match(/\/v1(\/.*)?$/);
    if (m) {
      const open = { "access-control-allow-origin": "*", "access-control-allow-methods": "GET, OPTIONS", "access-control-allow-headers": "content-type" };
      if (req.method === "OPTIONS") return new Response(null, { headers: open });
      if (req.method !== "GET") return json({ error: "method_not_allowed" }, 405, open);
      const r = DATA(m[1] || "", url.searchParams);
      const head = { ...open, "cache-control": "public, max-age=3600" };
      if (r.body && r.body.csv != null) return new Response(r.body.csv, { status: 200, headers: { ...head, "content-type": "text/csv; charset=utf-8", "content-disposition": `attachment; filename="shumaar-${r.body.name}.csv"` } });
      return json(r.body, r.status, head);
    }
    if (req.method === "OPTIONS") return new Response(null, { headers: cors });
    if (url.pathname.endsWith("/health")) return json({ ok: !!(env.ANTHROPIC_API_KEY && env.ASK_KV), log: !!env.DB, has: { mail: !!(env.CONTACT_MAIL && env.CONTACT_TO), key: !!env.ANTHROPIC_API_KEY, kv: !!env.ASK_KV, db: !!env.DB, token: !!env.PREWARM_TOKEN }, data: BUNDLE.built }, 200, cors);
    // Contact form: feedback, data-error reports and enquiries (saved in D1, emailed to the owner).
    if (url.pathname.endsWith("/contact")) return handleContact(req, env, ctx, json, cors);
    // Question log and feedback (from the page), and the private stats page.
    if (url.pathname.endsWith("/log") || url.pathname.endsWith("/fb")) {
      if (req.method !== "POST") return json({ code: "not_found" }, 404, cors);
      if (!env.DB) return json({ ok: false }, 200, cors);
      let o = {}; try { o = await req.json(); } catch (e) {}
      try { await (url.pathname.endsWith("/fb") ? logFeedback : logQuestion)(env.DB, o || {}); } catch (e) { console.log("log error", e.message); }
      return json({ ok: true }, 200, cors);
    }
    if (url.pathname.endsWith("/stats")) {
      if (!env.DB || !env.PREWARM_TOKEN || url.searchParams.get("token") !== env.PREWARM_TOKEN) return new Response("Not found", { status: 404 });
      const days = Math.min(Math.max(+url.searchParams.get("days") || 30, 1), 3650);
      let page = await statsPage(env.DB, days);
      try {
        const since = new Date(Date.now() - days * 864e5).toISOString().slice(0, 10);
        const rows = await contactRows(env.DB, since);
        const e = (x) => String(x == null ? "" : x).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
        const sec = `<section><h2>Contact messages</h2><p class="m">${rows.length} in this period, newest first.</p>` + (rows.length ? `<div class="tw"><table><tr><th>Date</th><th>Type</th><th>From</th><th>About</th><th>Message</th></tr>${rows.map((r) => { let c = {}; try { c = JSON.parse(r.ctx || "{}"); } catch (x) {} return `<tr><td>${e(r.day)}</td><td>${e(TYPES[r.type] || r.type)}</td><td>${e(r.name)}${r.email ? "<br>" + e(r.email) : ""}</td><td>${e(c.item || c.view || "")}</td><td style="white-space:pre-wrap">${e(r.msg)}</td></tr>`; }).join("")}</table></div>` : "") + `</section>`;
        page = page.replace('<section><h2>No answer', sec + '<section><h2>No answer');
      } catch (x) { console.log("contact stats error", x.message); }
      return new Response(page, { headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "x-robots-tag": "noindex" } });
    }
    if (url.pathname.endsWith("/sig")) return json({ sig: AskCore.sig(url.searchParams.get("q") || "") }, 200, cors);
    if (req.method !== "POST" || !url.pathname.endsWith("/ask")) return json({ code: "not_found" }, 404, cors);

    // Ask not configured yet (no KV store or API key): the page falls back to its own answers.
    if (!env.ASK_KV || !env.ANTHROPIC_API_KEY) return json({ code: "unavailable" }, 503, cors);

    let q = "";
    try { q = String((await req.json()).q || "").trim(); } catch (e) {}
    if (!q || q.length > 300) return json({ code: "bad_question" }, 400, cors);

    // 1. Saved answer?
    const key = cacheKey(q);
    const hit = await env.ASK_KV.get(key);
    if (hit) { ctx.waitUntil(logQuestion(env.DB, { q, kind: "munshi_saved" }).catch(() => {})); return json({ text: hit, cached: true }, 200, cors); }

    // 2. Limits (only questions that reach Claude count).
    const ip = req.headers.get("cf-connecting-ip") || "anon";
    const prewarm = env.PREWARM_TOKEN && req.headers.get("x-prewarm") === env.PREWARM_TOKEN; // lets prewarm.mjs fill the cache past the per-visitor limit
    if (!prewarm && !(await bump(env.ASK_KV, `r:${today()}:${ip}`, +(env.PER_IP_DAY || 10)))) return json({ code: "daily_limit" }, 429, cors);
    if (!prewarm && !(await bump(env.ASK_KV, `g:${today()}`, +(env.DAILY_CAP || 50)))) return json({ code: "daily_limit" }, 429, cors);

    // 3. Ask Claude.
    try {
      const { text, usage } = await answer(env, q);
      if (!text) return json({ code: "empty_completion", ...(prewarm ? { usage } : {}) }, 502, cors);
      const ttl = Math.max(60, +(env.CACHE_TTL || 259200));
      ctx.waitUntil(env.ASK_KV.put(key, text, { expirationTtl: ttl }));
      console.log(JSON.stringify({ q: normQ(q), key, usage }));
      if (!prewarm) ctx.waitUntil(logQuestion(env.DB, { q, kind: "munshi" }).catch(() => {}));
      return json({ text, cached: false }, 200, cors);
    } catch (e) {
      console.log("error", e.message);
      ctx.waitUntil(logQuestion(env.DB, { q, kind: "munshi_error" }).catch(() => {}));
      return json({ code: e.code || "upstream_error", status: e.status || 0, type: e.type || "" }, 502, cors);
    }
  },
};
