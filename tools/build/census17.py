"""Add Census 2017 district layers, and 2017 -> 2023 change layers, to districts.json.

Input: tools/data/census17_districts.csv, PBS Population and Housing Census 2017 district tables
(Table 1: population, sex ratio, urban share, household size; Table 5: age groups; Table 13: literacy 10+),
as digitised from the PBS PDFs by github.com/colincookman/pakistan_census and summed here from counts.
Checked against PBS published totals: literacy 58.92% Pakistan, 43.58% Balochistan.

Housing and amenity tables are left out: in the digitised copy some columns are misaligned, and 2017's
definitions of a pacca home and of water inside the home differ from 2023's.

A 2017 district is joined to a 2023 map polygon only when its boundary did not change: same name, and
PBS's 2017 population re-counted on 2023 boundaries (Census 2023 Table 1) within 1% of the 2017 table.
Split or redrawn districts (Karachi West/Keamari, Kalat/Surab, Killa Abdullah/Chaman, Loralai/Duki,
Kohistan, Chitral, the former Frontier Regions...) get no 2017 value.
"""
import json, re, sys, pandas as pd
DJ, GJ = "districts.json", "districts.geojson"
C23 = "tools/data/census23_districts.csv.gz"; C17 = "tools/data/census17_districts.csv"
D = json.load(open(DJ)); G = json.load(open(GJ)); c = pd.read_csv(C23); a = pd.read_csv(C17)

# --- 2023 polygon index -> census 2023 row (same rule as census23.py)
bypop = {int(r.population_2023): r.Index for r in c.itertuples()}
BYNAME = {"Chitral Upper": "Upper Chitral", "Kohistan Lower": "Lower Kohistan", "Kohistan Upper": "Upper Kohistan", "Shaheed Sikandarabad": "Surab"}
idx = {}
for i, f in enumerate(G["features"]):
    v = D["vals"][str(i)].get("c_pop")
    if v and int(v[0]) in bypop: idx[i] = bypop[int(v[0])]
    elif f["properties"]["n"] in BYNAME: idx[i] = int(c.index[c.district == BYNAME[f["properties"]["n"]]][0])

# --- 2017 measures
a = a[~a.district_2017.str.startswith("FR ")].copy()
a["urban_pct"] = a.urban_pct.fillna(0)
a["lit"] = 100 * a.lit_all / a.pop10_all; a["litf"] = 100 * a.lit_f / a.pop10_f; a["litm"] = 100 * a.lit_m / a.pop10_m
a["litgap"] = a.litm - a.litf; a["kids"] = 100 * a.age_0_14 / a.pop_2017; a["old"] = 100 * a.age_65_plus / a.pop_2017
norm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(district|agency)\b", "", str(s).lower()))
a["k"] = a.district_2017.map(norm); c["k"] = c.district.map(norm)
row23 = {r.k: r.Index for r in c.itertuples()}
join = {}  # polygon -> 2017 row
for r in a.itertuples():
    j = row23.get(r.k)
    if j is None: continue
    if abs(c.at[j, "population_2017"] / r.pop_2017 - 1) > 0.01: continue
    for i, jj in idx.items():
        if jj == j: join[i] = r.Index
print("2017 districts joined to unchanged 2023 polygons:", len(join))

PV = {"KHYBER PAKTUNKHWA": "Khyber Pakhtunkhwa", "FATA": "Khyber Pakhtunkhwa", "PUNJAB": "Punjab", "SINDH": "Sindh",
      "BALOCHISTAN": "Balochistan", "ISLAMABAD CAPITAL TERRITORY": "Islamabad ICT"}
A = pd.read_csv(C17); A["pv"] = A.province_2017.map(PV)  # province figures from every 2017 district, FR included

def prov(fn):
    out = {p: round(float(fn(g)), 1) for p, g in A.groupby("pv")}; out["Pakistan"] = round(float(fn(A)), 1); return out
P17 = {
    "lit": prov(lambda g: 100 * g.lit_all.sum() / g.pop10_all.sum()),
    "litf": prov(lambda g: 100 * g.lit_f.sum() / g.pop10_f.sum()),
    "litgap": prov(lambda g: 100 * g.lit_m.sum() / g.pop10_m.sum() - 100 * g.lit_f.sum() / g.pop10_f.sum()),
    "urb": prov(lambda g: (g.urban_pct.fillna(0) * g.pop_2017).sum() / g.pop_2017.sum()),
    "hh": prov(lambda g: (g.avg_hh_size * g.pop_2017).sum() / g.pop_2017.sum()),
    "kids": prov(lambda g: 100 * g.age_0_14.sum() / g.pop_2017[g.age_0_14.notna()].sum()),
    "old": prov(lambda g: 100 * g.age_65_plus.sum() / g.pop_2017[g.age_65_plus.notna()].sum()),
    "sexr": prov(lambda g: 100 * g.male.sum() / g.female.sum()),
}
c["pv"] = c.province.replace({"Islamabad Capital Territory": "Islamabad ICT"})
def prov23(fn):
    out = {p: round(float(fn(g)), 1) for p, g in c.groupby("pv")}; out["Pakistan"] = round(float(fn(c)), 1); return out
P23 = {"urb": prov23(lambda g: 100 * g.urban_population.sum() / g.population_2023.sum()),
       "hh": prov23(lambda g: g.population_2023.sum() / g.households.sum())}
SRC = "Pakistan Population and Housing Census 2017, district tables (PBS), digitised by the pakistan_census project; shares computed here from counts."
L = [  # code, 2017 column, 2023 layer, label, theme, hb, unit
    ("lit", "lit", "c_lit", "Literacy, 10+", "Education", False, "% of population 10+"),
    ("litf", "litf", "c_litf", "Female literacy, 10+", "Gender", False, "% of women 10+"),
    ("litgap", "litgap", "c_litgap", "Literacy gap, men minus women", "Gender", True, "percentage points"),
    ("urb", "urban_pct", "c_urb", "Urban population", "Population", None, "% of population"),
    ("hh", "avg_hh_size", "c_hh", "Average household size", "Population", None, "persons"),
    ("kids", "kids", "c_kids", "Children under 15", "Population", None, "% of population"),
    ("old", "old", "c_old", "People 65 and over", "Population", None, "% of population"),
    ("sexr", "sex_ratio", "c_sexr", "Males per 100 females", "Population", None, "males per 100 females"),
]
for k, col, c23, lab, th, hb, unit in L:
    code, ch = "c17_" + k, "ch_" + k
    D["inds"][code] = {"label": lab + " (Census 2017)", "src": "Census 2017", "theme": th, "hb": hb, "unit": unit, "rural": False,
                       "noN": True, "orig": SRC, "tier": "official",
                       "check": "Only districts whose boundaries did not change by 2023 are shown, so 2017 and 2023 compare like with like."}
    D["prov"][code] = P17[k]
    cu = "points" if unit.startswith("%") or unit == "percentage points" else unit
    D["inds"][ch] = {"label": lab + ", change 2017-23", "src": "Census 2017 and 2023", "theme": th, "hb": hb, "unit": cu, "rural": False,
                     "noN": True, "orig": SRC + " Census 2023 district results (PBS).", "tier": "official", "chg": True,
                     "check": "Census 2023 minus Census 2017, for districts whose boundaries did not change."}
    p23 = D["prov"].get(c23) or P23.get(k, {})
    if not D["prov"].get(c23) and k in P23: D["prov"][c23] = P23[k]
    D["prov"][ch] = {p: round(p23[p] - v, 1) for p, v in P17[k].items() if isinstance(p23.get(p), (int, float))}
    for i, r in join.items():
        v17 = a.at[r, col]
        if pd.isna(v17): continue
        v17 = round(float(v17), 2 if k == "hh" else 1)
        D["vals"][str(i)][code] = [v17, 99999]
        v23 = D["vals"][str(i)].get(c23)
        if v23 and v23[0] is not None: D["vals"][str(i)][ch] = [round(v23[0] - v17, 2 if k == "hh" else 1), 99999]
json.dump(D, open(DJ, "w"), separators=(",", ":"), ensure_ascii=False)
print("added", 2 * len(L), "layers;", "Pakistan literacy 2017:", P17["lit"]["Pakistan"])
