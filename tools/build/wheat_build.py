"""Wheat squeeze tracker -> wheat.json (runs weekly after tools/wheat_fetch.py).
Weekly: PBS SPI annexes (national average retail wheat per 10 kg, 20 kg flour bag, urea and DAP per 50 kg bag).
Months the annexes do not cover: WFP's five-market average of retail wheat and flour (within 3% of PBS where both exist).
World price: World Bank Pink Sheet, US hard red winter, at the State Bank's monthly exchange rate (tracker.json), before freight.
Harvest: May-June wholesale in Lahore (yearbook table 145, tools/data/wheat_wholesale.json); from 2026, and for 2022, the PBS national average.
Weeks whose value jumps more than 25% from the median of its neighbours are dropped as misread."""
import csv, json, statistics as st, datetime as dt
W = json.load(open("data_raw/wheat/weekly.json")); Y = json.load(open("tools/data/wheat_wholesale.json"))
SUP = {2009: 950, 2010: 950, 2011: 950, 2012: 1050, 2013: 1200, 2014: 1200, 2015: 1300, 2016: 1300, 2017: 1300, 2018: 1300, 2019: 1300, 2020: 1400, 2021: 1800, 2022: 2200, 2023: 3900, 2024: 3900, 2025: None, 2026: 3500, 2027: 4500}
K = [("wheat", "wheat10", 4), ("flour", "flour20", 1), ("urea", "urea_sona", 1), ("dap", "dap", 1)]
wk = sorted(W); ser = {}
for k, src, m in K:
    v = {w: W[w][src]["avg"] * m for w in wk if src in W[w]}; ks = sorted(v)
    for i, w in enumerate(ks):  # each sheet also prints last week's average: fill a missing week from it
        p = W[w][src].get("prev"); d = (dt.date.fromisoformat(w) - dt.timedelta(days=7)).isoformat()
        if p and not any(abs((dt.date.fromisoformat(x) - dt.date.fromisoformat(d)).days) <= 2 for x in ks): v[d] = p * m
        y = W[w][src].get("yago"); e = (dt.date.fromisoformat(w) - dt.timedelta(days=364)).isoformat()
        if y and not any(abs((dt.date.fromisoformat(x) - dt.date.fromisoformat(e)).days) <= 2 for x in v): v[e] = y * m
    ks = sorted(v); bad = [w for i, w in enumerate(ks) if abs(v[w] / st.median([v[x] for x in ks[max(0, i - 2):i + 3]]) - 1) > .25]
    if bad: print("dropped", k, bad)
    ser[k] = {w: v[w] for w in ks if w not in bad}
mon = {}
for k in ser:
    for w, v in ser[k].items(): mon.setdefault(w[:7], {}).setdefault(k, []).append(v)
ms = sorted(m for m in mon if m >= "2022-01"); full = []; a, b = map(int, ms[0].split("-"))
while f"{a}-{b:02d}" <= ms[-1]: full.append(f"{a}-{b:02d}"); b += 1; a, b = (a + 1, 1) if b > 12 else (a, b)
M = {k: [round(st.mean(mon[m][k]), 1) if m in mon and k in mon[m] else None for m in full] for k in ser}
wf = {}
for r in csv.DictReader(open("data_raw/wheat/wfp_wheat.csv")):
    if r["date"] >= "2022" and r["unit"] == "KG" and r["pricetype"] == "Retail": wf.setdefault((r["commodity"], r["date"][:7]), []).append(float(r["price"]))
allm = sorted({m for _, m in wf} | set(full)); M = {k: [dict(zip(full, M[k])).get(m) for m in allm] for k in M}; full = allm; nw = 0
for i, m in enumerate(full):
    for k, c, q in (("wheat", "Wheat", 40), ("flour", "Wheat flour", 20)):
        if M[k][i] is None and (c, m) in wf: M[k][i] = round(st.mean(wf[c, m]) * q, 1); nw += 1
        elif (c, m) in wf and k == "wheat" and abs(st.mean(wf[c, m]) * q / M[k][i] - 1) > .06: print("differs from WFP", m, M[k][i], st.mean(wf[c, m]) * q)
fx = json.load(open("tracker.json"))["usd"]; fx = dict(zip(fx["m"], fx["v"]))
pk = {r["month"]: float(r["Wheat, US HRW"]) for r in csv.DictReader(open("data_raw/wheat/pinksheet.csv")) if r["Wheat, US HRW"] not in ("", "…", "..")}
M["world"] = [round(pk[m] * fx[m] * .04) if m in pk and m in fx else None for m in full]
hv = []
for y, s in SUP.items():
    r = Y["Lahore"].get(f"{y-1}-{y%100:02d}"); v = [x for x in (r[10:12] if r else []) if x]
    src = "Lahore wholesale"
    if not v: v = [mean for m in (f"{y}-05", f"{y}-06") if m in full and (mean := M["wheat"][full.index(m)])]; src = "WFP survey average" if y < 2025 else "PBS survey average"
    hv.append([y, s, round(st.mean(v)) if v else None, src if v else None])
last = max(ser["wheat"]); L = {k: [max(ser[k]), round(ser[k][max(ser[k])])] for k in ser}
c = next(W[w]["wheat10"]["cities"] for w in reversed(wk) if W[w].get("wheat10", {}).get("cities"))
yago = {k: round(W[wk[-1]][s]["yago"] * m) for k, s, m in K if W[wk[-1]].get(s, {}).get("yago")}
json.dump({"updated": last, "months": full, "m": M, "weeks": sorted(ser["wheat"])[-60:], "latest": L, "yago": yago, "harvest": hv, "cities": {n: round(v * 4) for n, v in sorted(c.items(), key=lambda t: -t[1])}}, open("wheat.json", "w"), separators=(",", ":"))
print(last, L, yago); print(hv); [print(m, *[M[k][i] for k in M]) for i, m in enumerate(full)]
