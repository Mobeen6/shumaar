"""Add Census 1998 district layers, and 1998 -> 2023 change layers, to districts.json. Run after census17.py.

Input: tools/data/census98_glance.csv, PBS "District at a Glance" sheets of the 1998 Population and Housing
Census (one per district, as the districts stood in 2000-01), as read into tables by the Pakistan Data
Atlas (atlas.adaad.org; PBS open licence). Province figures are PBS's published 1998 Demographic Indicators.

A 1998 district is joined to a 2023 map polygon only when its boundary held from 1998 to 2023:
  1998 -> 2017: same name, and its 1998 population equals PBS's restatement of 1998 population on the 2017
                district (Census 2017 Table 1, column "1998") within 3% (small boundary adjustments barely move a rate);
  2017 -> 2023: the same rule census17.py uses (2017 population re-counted on 2023 boundaries within 1%).
Literacy, urban share, household size and sex ratio get change layers. Housing amenities (pacca homes,
electricity, gas for cooking, piped water) are shown for 1998 only: their definitions differ from 2023's.
"""
import json, re, pandas as pd
DJ, GJ = "districts.json", "districts.geojson"
D = json.load(open(DJ)); G = json.load(open(GJ))
c = pd.read_csv("tools/data/census23_districts.csv.gz"); a = pd.read_csv("tools/data/census17_districts.csv")
g = pd.read_csv("tools/data/census98_glance.csv")
norm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(city district|district|agency)\b", "", str(s).lower()))

bypop = {int(r.population_2023): r.Index for r in c.itertuples()}
BYNAME = {"Chitral Upper": "Upper Chitral", "Kohistan Lower": "Lower Kohistan", "Kohistan Upper": "Upper Kohistan", "Shaheed Sikandarabad": "Surab"}
idx = {}
for i, f in enumerate(G["features"]):
    v = D["vals"][str(i)].get("c_pop")
    if v and int(v[0]) in bypop: idx[i] = bypop[int(v[0])]
    elif f["properties"]["n"] in BYNAME: idx[i] = int(c.index[c.district == BYNAME[f["properties"]["n"]]][0])
c["k"] = c.district.map(norm); row23 = {r.k: r.Index for r in c.itertuples()}
a = a[~a.district_2017.str.startswith("FR ")].copy(); a["k"] = a.district_2017.map(norm)
g["k"] = g.district_1998.map(norm)
g.loc[g.urban_pct.isna(), "urban_pct"] = 0.0  # sheets print no urban line for wholly rural districts
g["litgap"] = g.litm - g.litf

join = {}
for r in g.itertuples():
    m = a[a.k == r.k]
    if len(m) != 1 or abs(m.pop_1998_on_2017.iloc[0] / r.pop_1998 - 1) > 0.03: continue
    j = row23.get(r.k)
    if j is None or abs(c.at[j, "population_2017"] / m.pop_2017.iloc[0] - 1) > 0.01: continue
    for i, jj in idx.items():
        if jj == j: join[i] = r.Index
print("1998 districts joined to unchanged 2023 polygons:", len(join))

# PBS Demographic Indicators, 1998 Census. KP 2023 includes the former FATA, so KP here is NWFP + FATA
# weighted by population (an approximation for rates).
PBS = {"Pakistan": (132352, 43.92, 54.81, 32.02, 32.50, 108.5), "NWFP": (17744, 35.41, 51.39, 18.82, 16.87, 105.0),
       "FATA": (3176, 17.42, 29.51, 3.00, 2.70, 108.4), "Punjab": (73621, 46.56, 57.20, 35.10, 31.27, 107.2),
       "Sindh": (30440, 45.29, 54.50, 34.78, 48.75, 112.2), "Balochistan": (6566, 24.83, 34.03, 14.09, 23.90, 114.6),
       "Islamabad ICT": (805, 72.88, 80.64, 62.39, 65.70, 117.0)}
def pv(col):
    out = {p: PBS[p][col] for p in ["Pakistan", "Punjab", "Sindh", "Balochistan", "Islamabad ICT"]}
    n, f = PBS["NWFP"], PBS["FATA"]; out["Khyber Pakhtunkhwa"] = round((n[0] * n[col] + f[0] * f[col]) / (n[0] + f[0]), 1)
    return out
P98 = {"lit": pv(1), "litf": pv(3), "litgap": {p: round(pv(2)[p] - pv(3)[p], 1) for p in pv(1)}, "urb": pv(4), "sexr": pv(5)}
P98["hh"] = {"Pakistan": round(float((g.avg_hh_size * g.pop_1998).sum() / g.pop_1998[g.avg_hh_size.notna()].sum()), 1)}

SRC = ("Pakistan Population and Housing Census 1998, District at a Glance (PBS), as tabulated by the Pakistan Data Atlas; "
       "province figures from PBS's 1998 Demographic Indicators.")
CHK = "Only districts whose boundaries held from 1998 to 2023 are shown, so 1998 and 2023 compare like with like."
L = [("lit", "lit", "c_lit", "Literacy, 10+", "Education", False, "% of population 10+"),
     ("litf", "litf", "c_litf", "Female literacy, 10+", "Gender", False, "% of women 10+"),
     ("litgap", "litgap", "c_litgap", "Literacy gap, men minus women", "Gender", True, "percentage points"),
     ("urb", "urban_pct", "c_urb", "Urban population", "Population", None, "% of population"),
     ("hh", "avg_hh_size", "c_hh", "Average household size", "Population", None, "persons"),
     ("sexr", "sex_ratio", "c_sexr", "Males per 100 females", "Population", None, "males per 100 females")]
ONLY = [("pacca", "pacca_pct", "Pacca housing units", "Living standards", False),
        ("elec", "elec_pct", "Housing units with electricity", "Living standards", False),
        ("gas", "gas_pct", "Housing units using gas for cooking", "Living standards", False),
        ("piped", "piped_pct", "Housing units with piped water", "Living standards", False)]
for k, col, c23, lab, th, hb, unit in L:
    code, ch = "c98_" + k, "ch98_" + k
    D["inds"][code] = {"label": lab + " (Census 1998)", "src": "Census 1998", "theme": th, "hb": hb, "unit": unit, "rural": False,
                       "noN": True, "orig": SRC, "tier": "official", "check": CHK}
    D["prov"][code] = P98.get(k, {})
    cu = "points" if unit.startswith("%") or unit == "percentage points" else unit
    D["inds"][ch] = {"label": lab + ", change 1998-2023", "src": "Census 1998 and 2023", "theme": th, "hb": hb, "unit": cu,
                     "rural": False, "noN": True, "chg": True, "orig": SRC + " Census 2023 district results (PBS).", "tier": "official",
                     "check": "Census 2023 minus Census 1998, for districts whose boundaries held throughout."}
    p23 = D["prov"].get(c23, {})
    D["prov"][ch] = {p: round(p23[p] - v, 1) for p, v in P98.get(k, {}).items() if isinstance(p23.get(p), (int, float))}
    for i, r in join.items():
        v98 = g.at[r, col]
        if pd.isna(v98): continue
        dp = 2 if k == "hh" else 1; v98 = round(float(v98), dp)
        D["vals"][str(i)][code] = [v98, 99999]
        v23 = D["vals"][str(i)].get(c23)
        if v23 and v23[0] is not None: D["vals"][str(i)][ch] = [round(v23[0] - v98, dp), 99999]
for k, col, lab, th, hb in ONLY:
    code = "c98_" + k
    D["inds"][code] = {"label": lab + " (Census 1998)", "src": "Census 1998", "theme": th, "hb": hb, "unit": "% of housing units",
                       "rural": False, "noN": True, "orig": SRC, "tier": "official",
                       "check": CHK + " Not compared with 2023: the 1998 definition differs."}
    D["prov"][code] = {}
    for i, r in join.items():
        v = g.at[r, col]
        if not pd.isna(v): D["vals"][str(i)][code] = [round(float(v), 1), 99999]
json.dump(D, open(DJ, "w"), separators=(",", ":"), ensure_ascii=False)
print("added", 2 * len(L) + len(ONLY), "layers")
