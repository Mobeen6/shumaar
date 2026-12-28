"""Wheat squeeze tracker, raw data (runs weekly in spi.yml).
1. PBS weekly SPI annex, Appendix-B: wheat grain (10 kg), fine flour and fertiliser (50 kg bag) by city and national
   average; Appendix-A: 20 kg flour bag. Weeks already in data_raw/spi are read from there; earlier weeks are fetched
   from pbs.gov.pk and only the needed rows are kept -> data_raw/wheat/weekly.csv
2. WFP food prices for Pakistan (HDX) -> data_raw/wheat/wfp_wheat.csv (wheat and wheat flour rows only)
3. World Bank Pink Sheet monthly prices -> data_raw/wheat/pinksheet.csv (wheat, urea, DAP)
4. Agriculture Policy Institute wheat policy analyses (cost of production) -> data_raw/wheat/*.pdf"""
import re, os, io, csv, sys, glob, json, html, subprocess, urllib.request, urllib.parse, datetime as dt
import openpyxl
D = "data_raw/wheat"; os.makedirs(D, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36", "Accept": "*/*"}
def get(u, t=90): return urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/?=&%"), headers=H), timeout=t).read()
isn = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)

def from_xlsx(b):
    wb = openpyxl.load_workbook(io.BytesIO(b), data_only=True); out = {}
    for ws in wb.worksheets:
        sec = None; heads = []
        for r in ws.iter_rows(values_only=True):
            r = list(r); s = [c for c in r if c is not None]
            if not s: continue
            if isinstance(s[0], str) and re.match(r"^\s*[A-Z]\s*:", s[0]): sec = s[0]; heads = []; continue
            if sec and not isn(s[0]) and re.search(r"Fertili|Wheat Rates", sec): heads.append(r)
            if not isn(s[0]) or len(s) < 5 or not isinstance(s[1], str): continue
            nm = " ".join(s[1].split())
            if sec and "Fertili" in sec:
                k = {"Sona Urea": "urea_sona"}.get(nm) or ("urea_other" if nm.startswith("Other Urea") else "dap" if nm.upper().startswith("DIA") else None)
                n = [x for x in s[2:] if isn(x)]
                if k and len(n) >= 5: out[k] = {"avg": n[-5], "prev": n[-4], "yago": n[-3]}
            elif sec and "Wheat Rates" in sec:
                n = [x for x in s[2:] if isn(x)]
                k = "wheat10" if nm.lower() == "wheat" else "flour_fine" if "fine" in nm.lower() else None
                if k and len(n) >= 5:
                    out[k] = {"avg": n[-3], "prev": n[-2]}
                    labs = []
                    for c in range(len(r)): labs.append(re.sub(r"\s*-\s*", "", "".join(str(h[c]) for h in heads if c < len(h) and h[c] is not None)))
                    out[k]["cities"] = {labs[i]: round(r[i], 2) for i in range(3, len(r)) if isn(r[i]) and labs[i] and not re.search(r"Average|%|\d", labs[i])}
            elif nm.startswith("Wheat Flour Bag"):
                n = [x for x in s[3:] if isn(x)]; out.setdefault("_fl", []).append(n)
    if out.get("_fl"):  # last block: ... min avg max, last week, year ago, %, %
        n = out.pop("_fl")[-1]
        for i in range(len(n) - 5):  # national avg sits before (prev, yago, %w, %y): check the arithmetic
            a, mx, pv, ya, w, y = n[i:i + 6]
            if pv and ya and abs((a / pv - 1) * 100 - w) < .06 and abs((a / ya - 1) * 100 - y) < .06: out["flour20"] = {"avg": a, "prev": pv, "yago": ya}; break
    return out
def from_pdf(b):
    open("/tmp/a.pdf", "wb").write(b); t = subprocess.run(["pdftotext", "-layout", "/tmp/a.pdf", "-"], capture_output=True, text=True).stdout; out = {}
    num = lambda l: [float(x.replace(",", "")) for x in re.findall(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?(?![\w])", l)]
    for l in t.splitlines():
        for k, p in [("urea_sona", r"^\s*1\s+Sona Urea"), ("urea_other", r"^\s*2\s+Other Urea[^)]*\)?"), ("dap", r"^\s*\d+\s+DIA Amun\.? Phosphate")]:
            m = re.match(p, l)
            if m:
                n = num(l[m.end():])
                if len(n) >= 5: out[k] = {"avg": n[-5], "prev": n[-4], "yago": n[-3]}
        m = re.match(r"^\s*1\s+Wheat\s+10\s*kg", l, re.I)
        if m:
            n = num(l[m.end():])
            if len(n) >= 5: out["wheat10"] = {"avg": n[-3], "prev": n[-2]}
        m = re.match(r"^\s*1\s+Wheat Flour Bag\s+20\s*Kg", l)
        if m:
            n = num(l[m.end():])
            for i in range(len(n) - 5):
                a, mx, pv, ya, w, y = n[i:i + 6]
                if pv and ya and abs((a / pv - 1) * 100 - w) < .06 and abs((a / ya - 1) * 100 - y) < .06: out["flour20"] = {"avg": a, "prev": pv, "yago": ya}; break
    return out

path = f"{D}/weekly.json"; W = json.load(open(path)) if os.path.exists(path) else {}
for f in sorted(glob.glob("data_raw/spi/*Annex*.xlsx")):
    tag = os.path.basename(f)[:10]
    if tag in W and "wheat10" in W[tag]: continue
    try: W[tag] = from_xlsx(open(f, "rb").read()); print(tag, "local", sorted(W[tag]))
    except Exception as e: print("fail", f, e)
t = dt.date.today(); t -= dt.timedelta(days=(t.weekday() - 3) % 7); miss = []
start = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else t - dt.timedelta(weeks=8)
B = "https://www.pbs.gov.pk/wp-content/uploads/2020/07/"
def week(t):
    for d in (t, t - dt.timedelta(days=1), t + dt.timedelta(days=1)):  # holidays move the week-end by a day
        s = f"{d:%d.%m.%Y}"
        for n in (f"Annex_{s}.xlsx", f"Annex_{s}.pdf", f"Annex-{s}.pdf", f"Annex_{s}-1.pdf", f"Annex_{s}-1.xlsx", f"Annexure_{s}.pdf", f"Annexure-{s}.pdf", f"annex_{s}.pdf"):
            try: b = get(B + n, 40)
            except Exception: continue
            try:
                with LOCK: r = from_xlsx(b) if n.endswith("xlsx") else from_pdf(b)
            except Exception as e: print("parse", n, e); continue
            if r: return t, d.isoformat(), n, r
    return t, None, None, None
import threading, concurrent.futures as cf
LOCK = threading.Lock(); todo = []
while t >= start:
    if not any((t + dt.timedelta(days=k)).isoformat() in W for k in (0, -1, 1)): todo.append(t)
    t -= dt.timedelta(weeks=1)
with cf.ThreadPoolExecutor(6) as ex:
    for t0, tag, n, r in ex.map(week, todo):
        if tag: W[tag] = r; print(tag, n, sorted(r), flush=True)
        else: miss.append(t0.isoformat())
        json.dump(dict(sorted(W.items())), open(path, "w"), indent=0)
json.dump(dict(sorted(W.items())), open(path, "w"), indent=0); print(len(W), "weeks; missing", miss, flush=True)

try:
    pk = json.loads(get("https://data.humdata.org/api/3/action/package_show?id=wfp-food-prices-for-pakistan"))
    u = next(r["url"] for r in pk["result"]["resources"] if r["url"].lower().endswith(".csv") and "food_prices" in r["url"].lower())
    rows = list(csv.reader(io.StringIO(get(u, 300).decode("utf8", "ignore")))); hd = rows[0]; ci = hd.index("commodity")
    keep = [hd] + [r for r in rows[1:] if len(r) > ci and "wheat" in r[ci].lower()]
    csv.writer(open(f"{D}/wfp_wheat.csv", "w", newline="")).writerows(keep); print("wfp", len(keep), keep[-1])
except Exception as e: print("wfp fail", e)
try:
    h = get("https://www.worldbank.org/en/research/commodity-markets").decode("utf8", "ignore")
    u = next(x for x in re.findall(r'href="([^"]+)"', h) if "Historical-Data-Monthly" in x)
    ws = openpyxl.load_workbook(io.BytesIO(get(html.unescape(u), 300)), data_only=True)["Monthly Prices"]
    R = [list(r) for r in ws.iter_rows(values_only=True)]; hi = next(i for i, r in enumerate(R) if any(isinstance(c, str) and "Wheat" in c for c in r))
    ix = [i for i, c in enumerate(R[hi]) if isinstance(c, str) and re.search(r"Wheat|Urea|DAP", c)]
    with open(f"{D}/pinksheet.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["month"] + [R[hi][i].strip() for i in ix])
        for r in R[hi + 1:]:
            if isinstance(r[0], str) and re.match(r"\d{4}M\d\d", r[0]) and r[0] >= "2015": w.writerow([r[0].replace("M", "-")] + [r[i] for i in ix])
    print("pinksheet ok", u)
except Exception as e: print("pinksheet fail", repr(e))
for y in ["2022-23", "2023-24", "2024-25", "2025-26", "2026-27"]:
    dest = f"{D}/api_wheat_policy_{y}.pdf"
    if os.path.exists(dest): continue
    for n in (f"Wheat Policy Analysis For {y} Crop.pdf", f"WHEAT POLICY ANALYSIS FOR {y} CROP.pdf", f"Wheat Policy Analysis for {y} Crop.pdf"):
        try:
            b = get("https://api.gov.pk/SiteImage/Policy/" + n, 120)
            if b[:4] == b"%PDF": open(dest, "wb").write(b); print("api", y, len(b)); break
        except Exception as e: err = e
    else: print("api none", y, err)
