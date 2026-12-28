"""Solar tubewells and groundwater: map layers and analysis (run after agcensus_pbs.py and agri.py).
Agricultural Census 2024 table 8.11 (tubewells by power), 8.15 (water depth when installed; Punjab and Sindh), 6.6 (crop
shares); water depth from the Mouza Census 2020 (m_depth); rain and heat from the site's climate layers.
Balochistan is left out: the census counts 2,440 solar wells there, the ministry's yearbook 40,520 in the same year.
Writes layers ag_solar, ag_sden, ag_diesel to districts.json and results to tools/data/tubewells.json."""
import json, re, importlib.util, sys, io, contextlib, numpy as np, pandas as pd
sys.argv = ["x"]
spec = importlib.util.spec_from_file_location("ac", "tools/build/agcensus_pbs.py"); ac = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(ac)
A = "data_raw/agcensus24/"; PV = {"PUNJAB": "Punjab", "SINDH": "Sindh", "KHYBER PAKHTUNKHWA": "Khyber Pakhtunkhwa"}
pw, crop, dep = {}, {}, {}
for f811, f66, f815 in [("TABLE8.11.xlsx", "TABLE6.6.xlsx", "TABLE8.15.xlsx"), ("sind_tab_8.11.xlsx", "sind_tab_6.6.xlsx", "sind_tab_8.15.xlsx"), ("TABLE-8.11.xlsx", "TABLE-6.6.xlsx", None)]:
    for r in ac.rows(A + f811):
        if isinstance(r[0], str) and ac.isunit(r[0]) and len(r) > 7:
            pw.setdefault(r[0].strip().upper(), [x if isinstance(x, (int, float)) else 0.0 for x in r[2:8]])  # total, electric, solar, diesel, petrol, other
    for u, d in ac.block(A + f66, ("TOTAL", "ALL FARMS", "ALL TENURES")).items():
        v = next(iter(d.values()), None)
        if v and len(v) > 2: crop[u] = v  # cropped area, wheat, rice, ...
    if f815:
        for r in ac.rows(A + f815):
            if isinstance(r[0], str) and ac.isunit(r[0]) and len(r) > 8:
                v = [x if isinstance(x, (int, float)) else 0.0 for x in r[2:12]]
                if sum(v): dep[r[0].strip().upper()] = sum(a * b for a, b in zip([25, 75, 125, 175, 225, 275, 325, 375, 425, 500], v)) / sum(v)
c = pd.read_csv("tools/data/agcensus24_district.csv"); c = c[(c.unit_level == "district") & c.prov.isin(PV) & (c.farms_implausible != True)].copy()
for i, k in enumerate(["tw", "elec", "solar", "diesel"]): c[k] = [pw.get(u, [np.nan] * 6)[i] for u in c.unit]
c["rice"] = [crop.get(u, [np.nan] * 3)[2] for u in c.unit]; c["dep24"] = [dep.get(u, np.nan) for u in c.unit]
D = json.load(open("districts.json")); G = json.load(open("districts.geojson"))
farm = {round(v["ag_farms"][0]): i for i, v in D["vals"].items() if "ag_farms" in v}  # agri.py already joined farms to polygons
c["i"] = [farm.get(round(x)) for x in c.farms]; print("not on map:", c[c.i.isna()].unit.tolist())
c["share"] = 100 * c.solar / c.tw; c["dsh"] = 100 * c.diesel / c.tw; c["sden"] = 1000 * c.solar / c.cultivated_area_ac
for v in D["vals"].values(): [v.pop(k, None) for k in ("ag_solar", "ag_sden", "ag_diesel")]
N = "Agricultural Census 2024, table 8.11 (PBS). Tubewells only, not lift pumps; districts with at least 500 tubewells."
CH = "PBS census count. Balochistan is left out: the census found 2,440 solar tubewells there, the food ministry's yearbook lists 40,520."
T = {p: pw[p] for p in PV}; tot = np.sum([T[p] for p in PV], axis=0); ca = {p: 0 for p in PV}
q = pd.read_csv("tools/data/agcensus24_district.csv"); q = q[q.unit_level == "province"].set_index("unit").cultivated_area_ac
for code, col, lab, unit, hb, fn in [("ag_solar", "share", "Tubewells that run on solar", "% of tubewells", None, lambda v, a: 100 * v[2] / v[0]),
        ("ag_diesel", "dsh", "Tubewells that run on diesel", "% of tubewells", True, lambda v, a: 100 * v[3] / v[0]),
        ("ag_sden", "sden", "Solar tubewells per 1,000 cultivated acres", "solar tubewells", None, lambda v, a: 1000 * v[2] / a)]:
    D["inds"][code] = {"label": lab, "src": "Agricultural Census 2024", "theme": "Agriculture", "hb": hb, "unit": unit, "rural": False, "noN": True, "orig": N, "tier": "official", "check": CH}
    D["prov"][code] = {PV[p]: round(fn(T[p], q[p]), 1) for p in PV}
    D["prov"][code]["Pakistan"] = round(fn(tot, sum(q[p] for p in PV)), 1)
    for r in c.itertuples():
        x = getattr(r, col)
        if r.i and r.tw >= 500 and pd.notna(x): D["vals"][r.i][code] = [round(float(x), 1), 99999]
for k, s in [("mz", "m_depth"), ("rain", "sat_rain"), ("hot", "ht_d45"), ("poor", "mpi_h")]: c[k] = [D["vals"].get(i, {}).get(s, [np.nan])[0] if i else np.nan for i in c.i]
x = c[(c.tw >= 500) & c.mz.notna()].copy(); x["ld"] = np.log2(x.mz); x["lsize"] = np.log(x.farm_area_ac / x.farms); x["canal"] = 100 * x.irrig_canal_only_ac / x.irrigated_area_ac
def ols(q, y, cols):
    q = q.dropna(subset=[y] + cols); X = np.column_stack([np.ones(len(q))] + [q[k] for k in cols] + [(q.prov == p).astype(float) for p in sorted(q.prov.unique())[1:]]).astype(float)
    Y = q[y].to_numpy(float); XI = np.linalg.inv(X.T @ X); b = XI @ X.T @ Y; e = Y - X @ b; h = np.einsum("ij,jk,ik->i", X, XI, X)
    se = np.sqrt(np.diag(XI @ (X.T * (e / (1 - h)) ** 2) @ X @ XI)); return {"n": len(q), "r2": round(1 - e @ e / ((Y - Y.mean()) @ (Y - Y.mean())), 2), **{k: [round(b[i + 1], 2), round(se[i + 1], 2)] for i, k in enumerate(cols)}}
M = {"share_depth": ols(x, "share", ["ld"]), "share_full": ols(x, "share", ["ld", "rain", "canal", "lsize", "poor", "hot", "rice"]),
     "sden_depth": ols(x, "sden", ["ld"]), "sden_full": ols(x, "sden", ["ld", "rain", "canal", "lsize", "poor", "hot", "rice"])}
y = x[x.dep24.notna()].copy(); y["ld24"] = np.log2(y.dep24); M["share_dep24"] = ols(y, "share", ["ld24"])
for k, v in M.items(): print(k, v)
print("spearman mouza vs farm census depth", round(y[["mz", "dep24"]].corr("spearman").iloc[0, 1], 2), "rice vs sden", round(x[["rice", "sden"]].corr("spearman").iloc[0, 1], 2), "rice vs share", round(x[["rice", "share"]].corr("spearman").iloc[0, 1], 2))
bands = []
for lo, hi, l in [(0, 60, "Under 60 ft"), (60, 100, "60 to 100 ft"), (100, 150, "100 to 150 ft"), (150, 9e9, "Over 150 ft")]:
    g = x[(x.mz >= lo) & (x.mz < hi)]; bands.append([l, len(g), round(100 * g.solar.sum() / g.tw.sum(), 1), round(1000 * g.solar.sum() / g.cultivated_area_ac.sum(), 1), round(g.solar.sum())])
print(bands)
w = x[(x.mz >= 100) & (x.solar >= 5000)].sort_values("solar", ascending=False)
name = lambda r: G["features"][int(r.i)]["properties"]["n"]
watch = [[name(r), PV[r.prov], round(r.solar), round(r.share), round(r.sden), round(r.mz)] for r in w.itertuples()]; print(watch, round(w.solar.sum()))
out = {"prov": {PV[p]: [round(v) for v in T[p]] for p in PV}, "bal": 2440, "bands": bands, "watch": watch, "watch_n": round(w.solar.sum()), "models": M, "n": len(x),
       "pts": [[name(r), PV[r.prov], round(r.mz), round(r.share, 1), round(r.sden, 1), round(r.solar)] for r in x.itertuples()],
       "book": {"src": "MNFSR Agricultural Statistics of Pakistan 2024-25, table 107", "Punjab": {"diesel": 1040295, "elec": 186590, "solar": None}, "Pakistan": {"solar": 42111, "total": 1565361},
                "punjab_diesel": {"2016-17": 941062, "2017-18": 944890, "2018-19": 798244, "2019-20": 819846, "2020-21": 1040294, "2021-22": 1040294, "2022-23": 1040294, "2023-24": 1040295, "2024-25": 1040295}}}
json.dump(out, open("tools/data/tubewells.json", "w"), indent=0); json.dump(D, open("districts.json", "w"), separators=(",", ":"), ensure_ascii=False)
print({k: D["prov"][k] for k in ("ag_solar", "ag_sden", "ag_diesel")})
