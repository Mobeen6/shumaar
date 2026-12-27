"""Census 2023 tehsil figures from PBS's district tables (Excel), fetched by tools/docs_fetch.py into data_raw/docs/
(census23_table_<n>_<province>_districts.xlsx). Writes tools/data/census23_tehsil_pbs.csv: one row per tehsil,
taluka or sub-division, with its district and province.
Tables: 1 (population, growth, household size, density, sex ratio, urban share), 5 (age groups), 12 (literacy),
20 (pakka homes), 22 (lighting, cooking fuel), 23 (drinking water), 24 (toilets). Shares computed here from counts."""
import re, openpyxl, pandas as pd
DOC = "data_raw/docs"; PV = {"punjab": "PUNJAB", "kp": "KHYBER PAKHTUNKHWA", "sindh": "SINDH", "balochistan": "BALOCHISTAN"}
LEAF = re.compile(r"\b(SUB-TEHSIL|TEHSIL|TALUKA|SUB-DIVISION|SUB DIVISION)$|^(SUB-DIVISION|SUB-TEHSIL) "); DIST = re.compile(r"\bDISTRICT$")
num = lambda x: float(x) if isinstance(x, (int, float)) else (0.0 if str(x).strip() in ("-", "") else None)

def rows(t, pv):
    ws = openpyxl.load_workbook(f"{DOC}/census23_table_{t}_{pv}_districts.xlsx", read_only=True, data_only=True).worksheets[0]
    for r in ws.iter_rows(values_only=True):
        r = [c for c in r if c is not None and c != ""]
        if r: yield r
def units(t, pv, inline=False, label="ALL LOCALITIES"):
    """{(district, unit): numbers}; unit rows are tehsils/talukas/sub-divisions."""
    out, dist, cur = {}, None, None
    for r in rows(t, pv):
        if not isinstance(r[0], str): continue
        s = re.sub(r"\s+", " ", r[0]).strip().upper()
        if DIST.search(s): dist, cur = s, None
        elif LEAF.search(s): cur = s
        else:
            if not inline and cur and s.startswith(label) and (dist, cur) not in out: out[(dist, cur)] = [num(x) for x in r[1:]]
            continue
        if inline and cur and len(r) > 3: out[(dist, cur)] = [num(x) for x in r[1:]]
    return out
def ages(pv):
    out, dist, cur = {}, None, None
    for r in rows(5, pv):
        if not isinstance(r[0], str): continue
        s = re.sub(r"\s+", " ", r[0]).strip().upper()
        if DIST.search(s): dist, cur = s, None; continue
        if LEAF.search(s): cur = s; continue
        if cur and len(r) > 1:
            d = out.setdefault((dist, cur), {})
            k = re.sub(r"\s+", " ", s)
            if k not in d: d[k] = num(r[1])
    return out
def lit(pv):
    out, dist, cur = {}, None, None
    for r in rows(12, pv):
        if not isinstance(r[0], str): continue
        s = re.sub(r"\s+", " ", r[0]).strip().upper()
        if DIST.search(s): dist, cur = s, None; continue
        if LEAF.search(s): cur = s; continue
        if cur and s.startswith("LITERATE %") and (dist, cur) not in out: out[(dist, cur)] = [num(x) for x in r[1:5]]
    return out

recs = []
for pv, P in PV.items():
    t1 = units(1, pv, inline=True); t5 = ages(pv); t12 = lit(pv)
    t20, t22, t23, t24 = units(20, pv), units(22, pv), units(23, pv), units(24, pv)
    for (d, u), v in t1.items():
        # table 1 row: area, pop, male, female, trans, sex ratio, density, urban %, hh size, pop 2017, growth
        r = {"province": P, "district": d, "unit": u, "unit_type": (LEAF.search(u).group(1) or LEAF.search(u).group(2)).lower().replace(" ", "-"),
             "area": v[0], "pop": v[1], "sexr": v[5], "dens": v[6], "urb": v[7], "hh": v[8], "pop17": v[9], "grow": v[10]}
        a = t5.get((d, u), {})
        if a.get("ALL AGES"):
            r["kids"] = 100 * a.get("UNDER 15", 0) / a["ALL AGES"]; r["old60"] = 100 * a.get("60 & ABOVE", 0) / a["ALL AGES"]
        l = t12.get((d, u))
        if l: r["lit"], r["litm"], r["litf"] = l[0], l[1], l[2]; r["gap"] = l[1] - l[2]
        h = t20.get((d, u))
        if h and h[0]: r["pacca"] = 100 * h[1] / h[0]
        h = t22.get((d, u))  # households, electricity, solar, other light, gas, LPG, firewood, other fuel, kitchen, no kitchen
        if h and h[0]: r["elec"], r["solar"], r["wood"] = 100 * h[1] / h[0], 100 * h[2] / h[0], 100 * h[6] / h[0]
        h = t23.get((d, u))  # households, improved, inside, outside, ...
        if h and h[0]: r["water"] = 100 * h[2] / h[0]
        h = t24.get((d, u))  # households, separate toilet, flush, non-flush, no toilet, ...
        if h and h[0]: r["notoil"] = 100 * h[4] / h[0]
        recs.append(r)
    print(pv, len(t1), "units;", "with literacy", sum(1 for k in t1 if k in t12), "housing", sum(1 for k in t1 if k in t22))
d = pd.DataFrame(recs)
d.to_csv("tools/data/census23_tehsil_pbs.csv", index=False, float_format="%.2f")
print(len(d), "rows"); print(d.describe().loc[["min", "max"]].round(1).to_string())
