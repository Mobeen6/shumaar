"""Add Census 2023 district layers (literacy, schooling, housing, amenities, age) to districts.json.

Input: tools/data/census23_districts.csv.gz, the PBS Census 2023 district aggregates as compiled by
pakdata (github.com/junaidaslam2006/pakData; PBS portal census23.pbos.gov.pk, verified there against
PBS Tables 1 and 12). Districts are joined to map polygons by exact 2023 population, which the
existing c_pop layer already holds; four polygons without c_pop are joined by name.
"""
import json, sys, pandas as pd
DJ = sys.argv[1] if len(sys.argv) > 1 else "districts.json"
GJ = sys.argv[2] if len(sys.argv) > 2 else "districts.geojson"
CSV = sys.argv[3] if len(sys.argv) > 3 else "tools/data/census23_districts.csv.gz"
D = json.load(open(DJ)); G = json.load(open(GJ)); c = pd.read_csv(CSV)
c["gap"] = c.literacy_rate_male_pct - c.literacy_rate_female_pct
PV = {"Islamabad Capital Territory": "Islamabad ICT"}
c["pv"] = c.province.replace(PV)

# map polygon index -> census row
bypop = {int(r.population_2023): r.Index for r in c.itertuples()}
BYNAME = {"Chitral Upper": "Upper Chitral", "Kohistan Lower": "Lower Kohistan",
          "Kohistan Upper": "Upper Kohistan", "Shaheed Sikandarabad": "Surab"}
idx = {}
for i, f in enumerate(G["features"]):
    v = D["vals"][str(i)].get("c_pop")
    if v and int(v[0]) in bypop: idx[i] = bypop[int(v[0])]
    elif f["properties"]["n"] in BYNAME:
        idx[i] = int(c.index[c.district == BYNAME[f["properties"]["n"]]][0])
assert len(idx) == 135, len(idx)

T12 = "Pakistan Population and Housing Census 2023, Table 12 (literacy, enrolment and out-of-school), district tables"
DET = "Pakistan Population and Housing Census 2023, district results (detailed records), PBS census portal"
CHK = "Census 2023 district results as published by PBS (portal figures compiled by the pakdata project); only shares are calculated here. "
# official PBS Table 12 province totals (literacy 10+: total, male, female)
LIT = {"Pakistan": (60.65, 68.00, 52.84), "Khyber Pakhtunkhwa": (51.09, 64.57, 37.15), "Punjab": (66.25, 71.98, 60.19),
       "Sindh": (57.54, 64.23, 50.21), "Balochistan": (42.01, 50.50, 32.80), "Islamabad ICT": (83.97, 88.23, 79.13)}
OOS = {"Pakistan": 35.6, "Punjab": 27, "Khyber Pakhtunkhwa": 37, "Sindh": 46, "Balochistan": 58, "Islamabad ICT": 15.1}

def wavg(col, w):
    out = {p: round(float((g[col] * g[w]).sum() / g[w].sum()), 1) for p, g in c.groupby("pv")}
    out["Pakistan"] = round(float((c[col] * c[w]).sum() / c[w].sum()), 1); return out

L = [  # code, column, label, theme, hb, unit, orig, extra check, provincial figures
 ("c_lit", "literacy_rate_pct", "Literacy, 10+ (Census 2023)", "Education", False, "% of population 10+", T12,
  "Province and national figures are PBS Table 12 totals.", {k: v[0] for k, v in LIT.items()}),
 ("c_litf", "literacy_rate_female_pct", "Female literacy, 10+ (Census 2023)", "Gender", False, "% of women 10+", T12,
  "Province and national figures are PBS Table 12 totals.", {k: v[2] for k, v in LIT.items()}),
 ("c_litgap", "gap", "Literacy gap, men minus women (Census 2023)", "Gender", True, "percentage points", T12,
  "Male literacy minus female literacy, 10+. Province and national figures from PBS Table 12 totals.",
  {k: round(v[1] - v[2], 1) for k, v in LIT.items()}),
 ("c_oosc", "out_of_school_5_16_pct", "Out of school, 5-16 (Census 2023)", "Education", True, "% of children 5-16", T12,
  "Never enrolled or dropped out. National figure is PBS's 35.6%; province figures as reported from the census (Dawn, 2025).", OOS),
 ("c_dis", "disability_pct", "Any functional difficulty (Census 2023)", "Health", True, "% of people", DET,
  "Washington Group questions (seeing, hearing, walking, remembering, self-care, communicating); counts any degree, including 'some difficulty', so it is far above counts of severe disability.", "pop"),
 ("c_abroad", "hh_member_abroad_pct", "Households with a member living abroad", "Work", None, "% of households", DET, "", "hh"),
 ("c_net", "hh_internet_pct", "Household internet (Census 2023)", "Digital", False, "% of households", DET,
  "The census and PSLM word the question differently, so levels are not comparable.", "hh"),
 ("c_mob", "hh_mobile_pct", "Household has a mobile phone", "Digital", False, "% of households", DET, "", "hh"),
 ("c_pacca", "hh_pacca_house_pct", "Brick or concrete (pacca) homes", "Living standards", False, "% of housing units", DET, "", "hh"),
 ("c_elec", "hh_electricity_pct", "Electricity as main lighting (Census 2023)", "Living standards", False, "% of households", DET,
  "Grid or other electricity as the main source of lighting; solar is shown separately.", "hh"),
 ("c_gas", "hh_gas_pct", "Piped gas for cooking (Census 2023)", "Living standards", False, "% of households", DET, "", "hh"),
 ("c_water", "hh_drinking_water_inside_pct", "Drinking water inside the home", "Living standards", False, "% of households", DET, "", "hh"),
 ("c_notoil", "hh_no_toilet_pct", "No toilet at home (Census 2023)", "Living standards", True, "% of households", DET, "", "hh"),
 ("c_kids", "age_0_14_pct", "Children under 15", "Population", None, "% of population", DET, "", "pop"),
 ("c_old", "age_65_plus_pct", "People 65 and over", "Population", None, "% of population", DET, "", "pop"),
 ("c_sexr", "sex_ratio_males_per_100_females", "Males per 100 females (Census 2023)", "Population", None, "males per 100 females",
  "Pakistan Population and Housing Census 2023, Table 1, district tables", "", "sexr"),
]
for code, col, lab, th, hb, unit, orig, xc, pv in L:
    note = "" if isinstance(pv, dict) else {"hh": "Province and national figures weight district shares by households.",
        "pop": "Province and national figures weight district shares by population.", "sexr": ""}[pv]
    D["inds"][code] = {"label": lab, "src": "Census 2023", "theme": th, "hb": hb, "unit": unit, "rural": False, "noN": True,
                       "orig": orig, "tier": "official", "check": (CHK + xc + " " + note).strip()}
    if pv == "sexr":
        s = c.groupby("pv")[["male", "female"]].sum(); pv = {p: round(100 * r.male / r.female, 1) for p, r in s.iterrows()}
        pv["Pakistan"] = round(100 * c.male.sum() / c.female.sum(), 1)
    elif pv == "hh": pv = wavg(col, "households")
    elif pv == "pop": pv = wavg(col, "population_2023")
    D["prov"][code] = pv
    for i, r in idx.items():
        D["vals"][str(i)][code] = [round(float(c.at[r, col]), 1), 99999]
json.dump(D, open(DJ, "w"), separators=(",", ":"), ensure_ascii=False)
print("added", len(L), "layers to", len(idx), "districts")
