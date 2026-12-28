"""Static district pages for search engines: d/<slug>/index.html for every district, plus sitemap.xml.
Each page carries the district's main figures as plain HTML (readable without JavaScript), its province and
Pakistan for comparison, its rank among districts, its tehsils, and links into the interactive site.
Run: python3 tools/build/district_pages.py [slug ...]   (no args: all districts)"""
import json, os, re, sys, html, math, datetime
D = json.load(open("districts.json")); G = json.load(open("districts.geojson"))
TEH = json.load(open("tehsils.json")) if os.path.exists("tehsils.json") else {"features": []}
SITE = "https://shumaar.org"
slug = lambda s: re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))
esc = html.escape

SECTIONS = [
  ("People", ["c_pop", "c_grow", "c_urb", "c_hh", "c_kids", "c_old", "c_sexr", "c_abroad"]),
  ("Schooling", ["c_lit", "c_litf", "c_litgap", "ch_lit", "oosc"]),
  ("Health", ["imm", "n_stunt", "a_hm60", "c_dis"]),
  ("Homes and services", ["c_pacca", "c_elec", "ch_elec", "c_solar", "c_gas", "c_wood", "ch_wood", "c_water", "c_notoil", "ch_notoil", "c_net"]),
  ("Poverty and income", ["mpi_h", "rwi", "nl_pc"]),
  ("Climate and hazards", ["ht_n30", "pm_d55", "fl_pop", "hz_n"]),
  ("Farming", ["ag_farms", "ag_size", "ag_small", "ag_irr", "ag_solar", "cr_farm"]),
  ("Courts and crime", ["ct24", "ct_clr", "cr_mur", "crm_all", "crm_kid", "crm_rob", "crm_mvt"]),
]
def val(i, k):
    v = D["vals"].get(str(i), {}).get(k)
    return v[0] if v and v[0] is not None and not (isinstance(v[0], float) and math.isnan(v[0])) else None
def fmt(v, ind):
    if v is None: return "–"
    u = ind.get("unit", "")
    if abs(v) >= 1e6: s = f"{v/1e6:,.1f}m"
    elif abs(v) >= 1000: s = f"{v:,.0f}"
    elif abs(v) >= 100: s = f"{v:,.0f}"
    elif u in ("persons", "people", "index") or "Rs" in u: s = f"{v:,.2f}" if abs(v) < 10 and u == "index" else f"{v:,.1f}"
    else: s = f"{v:,.1f}"
    if u.startswith("%"): s += "%"
    elif u.startswith("Rs billion"): s = "Rs " + s + "bn"
    elif u in ("points", "percentage points"): s = ("+" if v > 0 else "") + s + " pts"
    return s
def short(lab): return re.sub(r"\s*\((Census 2023|Agricultural Census 2024)\)", "", lab)

# ranks for every measure, among districts with a value
RANK = {}
for sec, ks in SECTIONS:
    for k in ks:
        if k not in D["inds"]: continue
        xs = sorted([(val(i, k), i) for i in range(len(G["features"])) if val(i, k) is not None], reverse=True)
        hb = D["inds"][k].get("hb")
        order = xs if hb is not True else xs[::-1]  # rank 1 = best when there is a better direction; = highest otherwise
        if hb is False or hb is None: order = xs
        RANK[k] = ({i: n + 1 for n, (_, i) in enumerate(order)}, len(order))

def outline(feat_i, W=220, H=200):
    """Pakistan outline with the district filled, equirectangular, as an inline SVG."""
    def rings(g):
        if g["type"] == "Polygon": return g["coordinates"]
        return [r for p in g["coordinates"] for r in p]
    allx, ally = [], []
    for f in G["features"]:
        for r in rings(f["geometry"]):
            for x, y in r: allx.append(x); ally.append(y)
    x0, x1, y0, y1 = min(allx), max(allx), min(ally), max(ally)
    k = min(W / (x1 - x0), H / (y1 - y0)); ox = (W - (x1 - x0) * k) / 2; oy = (H - (y1 - y0) * k) / 2
    P = lambda x, y: f"{ox + (x - x0) * k:.1f},{oy + (y1 - y) * k:.1f}"
    def path(g, step):
        return "".join("M" + "L".join(P(*pt) for pt in r[::step]) + "Z" for r in rings(g) if len(r) > 3)
    others = "".join(path(f["geometry"], 4) for j, f in enumerate(G["features"]) if j != feat_i)
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Location of the district in Pakistan" class="loc">'
            f'<path d="{others}" class="o"/><path d="{path(G["features"][feat_i]["geometry"], 1)}" class="me"/></svg>')

CSS = """:root{--paper:#f3f5f4;--sheet:#fff;--ink:#16231f;--muted:#5b6a65;--rule:#d5ddda;--good:#2e7d4f;--bad:#a8402f;--accent:#1d6b5a;--mapo:#cdd8d4}
@media (prefers-color-scheme:dark){:root{--paper:#111816;--sheet:#18211e;--ink:#e4ebe8;--muted:#97a69f;--rule:#2c3833;--good:#6cc28d;--bad:#e07a66;--accent:#5fb89f;--mapo:#33413b;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.55 Poppins,system-ui,sans-serif}
a{color:var(--accent)}header{background:var(--sheet);border-bottom:1px solid var(--rule)}
.wrap{max-width:980px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
header .wrap{display:flex;align-items:center;justify-content:space-between;padding-block:12px;gap:12px}
.brand{font-weight:600;text-decoration:none;color:var(--ink);letter-spacing:.06em;font-size:13px}.brand b{font:700 22px 'Noto Nastaliq Urdu',serif;letter-spacing:0;margin-right:8px;color:var(--accent)}
.crumb{font-size:12.5px;color:var(--muted);margin:20px 0 4px}.crumb a{color:var(--muted)}
h1{font:700 clamp(28px,5vw,40px)/1.15 Literata,Georgia,serif;margin:0 0 6px;text-wrap:balance}
.lede{max-width:68ch;color:var(--ink);margin:0 0 6px}.sub{color:var(--muted);font-size:13.5px;margin:0}
.top{display:grid;grid-template-columns:minmax(0,1fr) 220px;gap:24px;align-items:start;padding-block:8px 18px}
@media(max-width:700px){.top{grid-template-columns:minmax(0,1fr) 110px;gap:14px}.top .cta{font-size:13px;padding:8px 12px}}
.loc{width:100%;height:auto}.loc .o{fill:var(--mapo);stroke:var(--sheet);stroke-width:.6}.loc .me{stroke:var(--ink);stroke-width:.8}.loc .me{fill:var(--accent)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:14px 0 4px}
.tile{background:var(--sheet);border:1px solid var(--rule);border-radius:10px;padding:10px 12px}.tile .k{font-size:12px;color:var(--muted)}.tile .v{font-size:22px;font-weight:600}.tile .c{font-size:12px;color:var(--muted)}
section{background:var(--sheet);border:1px solid var(--rule);border-radius:12px;padding:14px 16px;margin:14px 0}
h2{font:700 20px Literata,Georgia,serif;margin:0 0 8px}
.tw{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}
th{font-weight:500;color:var(--muted);font-size:12px;text-align:right;padding:6px 8px;border-bottom:1px solid var(--rule)}th:first-child{text-align:left}
td{padding:7px 8px;border-bottom:1px solid var(--rule);text-align:right;white-space:nowrap}td:first-child{text-align:left;white-space:normal;min-width:180px}
td.v{font-weight:600}td.good{color:var(--good)}td.bad{color:var(--bad)}td small{display:block;color:var(--muted);font-size:11.5px;font-weight:400}
.cta{display:inline-block;margin:8px 10px 0 0;padding:9px 14px;border-radius:999px;background:var(--accent);color:var(--sheet);text-decoration:none;font-weight:500;font-size:14px}
.cta.alt{background:none;color:var(--accent);border:1px solid var(--accent)}
.links{columns:3 160px;font-size:13.5px;padding:0;list-style:none;margin:0}.links li{margin:2px 0}
footer{color:var(--muted);font-size:12.5px;padding-block:18px 40px}
@media(max-width:560px){table{font-size:12.5px}th,td{padding:6px 3px}th{font-size:11px}td:first-child{min-width:0;white-space:normal}td small{font-size:10.5px}th.pv,td.pv,.tm{display:none}.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}section{padding:12px}}"""

def page(i):
    f = G["features"][i]; n, p = f["properties"]["n"], f["properties"]["p"]; s = slug(n)
    pv = lambda k: D["prov"].get(k, {}).get(p); pk = lambda k: D["prov"].get(k, {}).get("Pakistan")
    v = lambda k: val(i, k)
    def rk(k):
        r = RANK.get(k); return (r[0].get(i), r[1]) if r else (None, None)
    pop, lit, litf, pac = v("c_pop"), v("c_lit"), v("c_litf"), v("c_pacca")
    # lede, built only from figures present
    bits = []
    if pop: bits.append(f"{esc(n)} district, in {esc(p)}, had {pop/1e6:.1f} million people at the 2023 census" if pop >= 1e6 else f"{esc(n)} district, in {esc(p)}, had {pop:,.0f} people at the 2023 census")
    if lit is not None:
        r, N = rk("c_lit"); bits.append(f"{lit:.0f}% of people aged 10 and over can read and write (Pakistan {pk('c_lit'):.0f}%), {ordinal(r)} of {N} districts")
    if litf is not None: bits.append(f"{litf:.0f}% of women can")
    lede = "; ".join(bits[:1]) + ". " + (bits[1][0].upper() + bits[1][1:] + (", and " + bits[2] if len(bits) > 2 else "") + "." if len(bits) > 1 else "")
    rows_html = ""
    for sec, ks in SECTIONS:
        trs = ""
        for k in ks:
            ind = D["inds"].get(k)
            if not ind or v(k) is None: continue
            x, a, b = v(k), pv(k), pk(k); hb = ind.get("hb"); cls = ""
            if hb is not None and b is not None and b != 0 and abs(x - b) / abs(b) > 0.12: cls = "good" if (x > b) == (hb is False) else "bad"
            r, N = rk(k)
            trs += (f'<tr><td>{esc(short(ind["label"]))}<small>{esc(ind.get("src", ""))}</small></td><td class="v {cls}">{fmt(x, ind)}</td>'
                    f'<td class="pv">{fmt(a, ind)}</td><td>{fmt(b, ind)}</td><td>{ordinal(r) if r else "–"}<small>of {N}</small></td></tr>')
        if trs:
            rows_html += (f'<section><h2>{sec}</h2><div class="tw"><table><thead><tr><th>Measure</th><th>{esc(n)}</th><th class="pv">{esc(p)}</th><th>Pakistan</th><th>Rank</th></tr></thead>'
                          f'<tbody>{trs}</tbody></table></div></section>')
    # tehsils
    th = [t["properties"] for t in TEH["features"] if t["properties"].get("lit") is not None and slug(t["properties"]["d"]) == s]
    teh = ""
    if th:
        trs = "".join(f'<tr><td>{esc(t["n"])}<small>{esc(t["t"])}</small></td><td>{t.get("pop", 0):,.0f}</td><td>{t["lit"]:.1f}%</td><td class="tm">{t.get("litf", 0):.1f}%</td><td>{t.get("old60", 0):.1f}%</td><td class="tm">{t.get("pacca", 0):.1f}%</td></tr>'
                      for t in sorted(th, key=lambda t: -t.get("pop", 0)))
        teh = (f'<section><h2>Tehsils</h2><div class="tw"><table><thead><tr><th>Tehsil</th><th>People</th><th>Literacy</th><th class="tm">Women\'s literacy</th><th>Aged 60+</th><th class="tm">Pacca homes</th></tr></thead>'
               f'<tbody>{trs}</tbody></table></div><p class="sub" style="margin-top:8px">Census 2023 tehsil tables.</p></section>')
    sibs = sorted((g["properties"]["n"] for g in G["features"] if g["properties"]["p"] == p and g["properties"]["n"] != n and val(G["features"].index(g), "c_pop")))
    sib = "".join(f'<li><a href="/d/{slug(x)}/">{esc(x)}</a></li>' for x in sibs)
    tiles = ""
    for k, lab in [("c_pop", "People, 2023"), ("c_lit", "Literacy, 10+"), ("mpi_h", "Multidimensionally poor"), ("c_pacca", "Pacca homes"), ("ht_n30", "Hot nights a year")]:
        ind = D["inds"].get(k)
        if ind and v(k) is not None:
            b = pk(k); tiles += f'<div class="tile"><div class="k">{lab}</div><div class="v">{fmt(v(k), ind)}</div><div class="c">Pakistan {fmt(b, ind) if b is not None else "–"}</div></div>'
    title = f"{n} district, {p}: people, schooling, health, poverty and climate"
    desc = re.sub(r"<[^>]+>", "", lede)[:300]
    deep = f"{SITE}/#profile/{slug(n + '-' + p)}"
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": f"{n} district statistics", "description": desc,
          "url": f"{SITE}/d/{s}/", "spatialCoverage": {"@type": "Place", "name": f"{n}, {p}, Pakistan"},
          "creator": {"@type": "Organization", "name": "Shumaar", "url": SITE}, "isAccessibleForFree": True,
          "temporalCoverage": "2019/2026", "keywords": [n, p, "Pakistan", "district", "census 2023", "literacy", "poverty"]}
    return s, f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)} | Shumaar</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{SITE}/d/{s}/">
<meta property="og:title" content="{esc(n)} district in numbers | Shumaar"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{SITE}/d/{s}/"><meta property="og:type" content="article">
<link rel="icon" href="/favicon.svg"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,700&family=Poppins:wght@400;500;600&display=swap">
<script type="application/ld+json">{json.dumps(ld)}</script><style>{CSS}</style></head><body>
<header><div class="wrap"><a class="brand" href="/"><b>شمار</b>SHUMAAR</a><a href="/#ask" style="font-size:14px">Ask anything about Pakistan →</a></div></header>
<main class="wrap"><p class="crumb"><a href="/">Shumaar</a> › <a href="/#districts">Districts</a> › {esc(p)}</p>
<div class="top"><div><h1>{esc(n)} district</h1><p class="lede">{lede}</p><p class="sub">{esc(p)}, Pakistan. Figures from Census 2023, household surveys, satellites and official records; ranks are among Pakistan's districts, 1st being the best where better is clear, otherwise the highest.</p>
<a class="cta" href="{deep}">Open the full {esc(n)} profile</a><a class="cta alt" href="/#ask/{esc(n)}">Ask about {esc(n)}</a></div>{outline(i)}</div>
<div class="tiles">{tiles}</div>
{rows_html}{teh}
<section><h2>Other districts in {esc(p)}</h2><ul class="links">{sib}</ul></section>
</main><footer class="wrap">Shumaar is free and has no ads. Green and red mark figures more than 12% better or worse than Pakistan's. Every figure, with its source, is on <a href="{deep}">the district map</a>, where each chart downloads as CSV. Built {datetime.date.today():%d %b %Y}.</footer>
</body></html>"""

def ordinal(n):
    if not n: return "–"
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

want = set(sys.argv[1:])
urls = []
for i, f in enumerate(G["features"]):
    if val(i, "c_pop") is None: continue
    s = slug(f["properties"]["n"])
    if want and s not in want: continue
    s, h = page(i); os.makedirs(f"d/{s}", exist_ok=True); open(f"d/{s}/index.html", "w").write(h); urls.append(f"{SITE}/d/{s}/")
if not want:
    sm = "".join(f"<url><loc>{u}</loc></url>" for u in [SITE + "/"] + urls)
    open("sitemap.xml", "w").write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
print(len(urls), "pages")
