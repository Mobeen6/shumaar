"""Farming layers: Agricultural Census 2024 (PBS) and bank credit to farming by district (SBP).

Inputs (built from PBS's own Agricultural Census 2024 Excel tables by tools/build/agcensus_pbs.py, and from SBP's
district-wise agriculture credit Excel releases by tools/build/sbp_agcredit.py):
  tools/data/agcensus24_district.csv   farms, land, tenure, irrigation, crops, livestock, machinery
  tools/data/agcredit_district_fy.csv  farm and non-farm credit disbursed by district and fiscal year
Districts are joined to map polygons by name; shares and rates are computed here.
Credit per acre or per farm is left out: loans are booked where the branch sits, so city districts (Hyderabad, Lahore) look absurdly high.
Tubewells by power source are added by tubewells.py, without Balochistan (its solar count disagrees with the yearbook).
"""
import json, re, pandas as pd
DJ, GJ = "districts.json", "districts.geojson"
D = json.load(open(DJ)); G = json.load(open(GJ))
ac = pd.read_csv("tools/data/agcensus24_district.csv", dtype={"district_code": str})
cr = pd.read_csv("tools/data/agcredit_district_fy.csv", dtype={"district_code": str})

def norm(s):
    s = str(s).lower(); s = re.sub(r"\b(district|agency|tribal)\b", "", s)
    return re.sub(r"[^a-z]", "", s)
ALIAS = {"shaheedbenazirabad": "shaheedbenazirabad", "nawabshah": "shaheedbenazirabad", "kambarshahdadkot": "kambarshahdadkot",
         "qambarshahdadkot": "kambarshahdadkot", "kashmore": "kashmor", "dikhan": "deraismailkhan", "dgkhan": "deraghazikhan",
         "malakand": "malakand", "malakandprotectedarea": "malakand", "torghar": "torghar", "kohistanupper": "upperkohistan",
         "kohistanlower": "lowerkohistan", "chitralupper": "upperchitral", "chitrallower": "lowerchitral", "upperchitral": "upperchitral",
         "lowerchitral": "lowerchitral", "centralkarachi": "karachicentral", "eastkarachi": "karachieast", "westkarachi": "karachiwest",
         "southkarachi": "karachisouth", "korangikarachi": "korangi", "malirkarachi": "malir", "kiamari": "keamari", "layyah": "leiah",
         "lasbela": "lasbela", "lesbela": "lasbela", "shaheedsikandarabad": "surab", "jaffarabad": "jafarabad", "naseerabad": "nasirabad",
         "killasaifullah": "qillasaifullah", "killaabdullah": "qillaabdullah", "sujawal": "sujawal", "tandomuhammadkhan": "tandomuhammadkhan",
         "nowshero feroze": "naushahroferoze", "naushahroferoze": "naushahroferoze", "noshkiferoze": "naushahroferoze", "mirpurkhas": "mirpurkhas",
         "tandoallahyar": "tandoallahyar", "shikarpur": "shikarpur", "southwaziristanlower": "lowersouthwaziristan",
         "southwaziristanupper": "uppersouthwaziristan", "islamabadict": "islamabad", "islamabadcapitalterritory": "islamabad", "ict": "islamabad"}
# SBP's district spellings
ALIAS.update({"abbotabad": "abbottabad", "bajuragency": "bajaur", "battagram": "batagram", "bolan": "kachhi", "bunair": "buner",
              "chitral": "lowerchitral", "dirlower": "lowerdir", "dirupper": "upperdir", "gawadar": "gwadar", "gizer": "ghizer",
              "jaccobabad": "jacobabad", "jehlum": "jhelum", "kambershadadkot": "kambarshahdadkot", "kashmorekandhkot": "kashmor",
              "kechturbat": "kech", "nausheroferoz": "naushahroferoze", "nowshehra": "nowshera", "poonchrawlakot": "poonch", "sibbi": "sibi",
              "hunzanagar": "hunza", "kashmore": "kashmor", "bajur": "bajaur"})
key = lambda s: ALIAS.get(norm(s), norm(s))
poly = {}
for i, f in enumerate(G["features"]):
    poly.setdefault(key(f["properties"]["n"]), []).append(i)

def join(names):
    out, miss = {}, []
    for r, n in names:
        k = key(n)
        if k in poly and len(poly[k]) == 1: out[poly[k][0]] = r
        else: miss.append(n)
    return out, miss

for v in D["vals"].values():
    for k in [k for k in v if k.startswith("ag_") or k in ("cr_farm", "cr_small", "cr_acre", "cr_reach")]: v.pop(k)
# --- Agricultural Census 2024
d = ac[(ac.unit_level == "district") & (ac.farms_implausible != True)].copy()  # 17 districts flagged: farm counts implausibly low
d["small"] = 100 * (d.farms_under1 + d.farms_1_to_2_5) / d.farms
d["size"] = d.farm_area_ac / d.farms
d["tenant"] = 100 * (d.farms_tenant + d.farms_owner_cum_tenant) / d.farms
d["female"] = 100 * d.farms_female / d.farms
d["irr"] = 100 * d.irrigated_area_ac / d.cultivated_area_ac
d["tube"] = 100 * d.irrig_tubewell_only_ac / d.irrigated_area_ac
d["tract"] = 1000 * d.tractors / d.farms
d["solar"] = 100 * d.tubewells_solar / d.tubewells
d["herd"] = (d.cattle + d.buffaloes) / d.farms
d["wheat"] = 100 * d.wheat_area_ac / d.cropped_area_ac
d["int"] = d.cropping_intensity_pct
pj, miss = join(list(zip(d.index, d.unit)))
print("ag census joined", len(pj), "unmatched:", miss)
P = ac[ac.unit_level.isin(["province", "country"])].copy()
P["pv"] = P.unit.str.title().replace({"Islamabad Capital Territory": "Islamabad ICT"})
SRC = "PBS Agricultural Census 2024, district tables (weighted estimates); shares computed here."
L = [("ag_farms", "farms", "Farms (Agricultural Census 2024)", None, "farms", 0),
     ("ag_size", "size", "Average farm size", None, "acres", 1),
     ("ag_small", "small", "Farms under 2.5 acres", None, "% of farms", 1),
     ("ag_tenant", "tenant", "Farms worked by tenants", None, "% of farms (tenant or owner-cum-tenant)", 1),
     ("ag_female", "female", "Farms run by women", False, "% of farms", 2),
     ("ag_irr", "irr", "Farmland that is irrigated", False, "% of cultivated area", 1),
     ("ag_tube", "tube", "Irrigated land watered only by tubewells", None, "% of irrigated area", 1),
     ("ag_int", "int", "Cropping intensity", False, "cropped area as % of cultivated area", 1),
     ("ag_tract", "tract", "Tractors per 1,000 farms", False, "tractors", 1),
     ("ag_herd", "herd", "Cattle and buffaloes per farm", None, "animals", 1),
     ("ag_wheat", "wheat", "Wheat's share of cropped area", None, "% of cropped area", 1)]
def provvals(col):
    out = {}
    for r in P.itertuples():
        f = r._asdict(); s = pd.Series(f)
        try:
            v = {"farms": s.farms, "size": s.farm_area_ac / s.farms, "small": 100 * (s.farms_under1 + s.farms_1_to_2_5) / s.farms,
                 "tenant": 100 * (s.farms_tenant + s.farms_owner_cum_tenant) / s.farms, "female": 100 * s.farms_female / s.farms,
                 "irr": 100 * s.irrigated_area_ac / s.cultivated_area_ac, "tube": 100 * s.irrig_tubewell_only_ac / s.irrigated_area_ac,
                 "int": s.cropping_intensity_pct, "tract": 1000 * s.tractors / s.farms, "solar": 100 * s.tubewells_solar / s.tubewells,
                 "herd": (s.cattle + s.buffaloes) / s.farms, "wheat": 100 * s.wheat_area_ac / s.cropped_area_ac}[col]
            if pd.notna(v): out[r.pv] = round(float(v), 1)
        except Exception: pass
    return out
for code, col, lab, hb, unit, dp in L:
    D["inds"][code] = {"label": lab, "src": "Agricultural Census 2024", "theme": "Agriculture", "hb": hb, "unit": unit, "rural": False,
                       "noN": True, "orig": SRC, "tier": "official", "check": "PBS's weighted estimates from the census of farms."}
    D["prov"][code] = provvals(col)
    for i, r in pj.items():
        v = d.at[r, col]
        if pd.notna(v) and v != float("inf"): D["vals"][str(i)][code] = [round(float(v), dp), 99999]

# --- Bank credit to farming, FY2023-24 (latest), against farms and cultivated land from the 2024 census
c24 = cr[cr.fiscal_year == "2023-24"].groupby("district", as_index=False).agg(
    farm=("farm_disbursed_mn", "sum"), subs=("farm_subsistence_mn", "sum"), borrowers=("farm_borrowers", "sum"), province=("province", "first"))
cj, miss = join(list(zip(c24.index, c24.district)))
print("credit joined", len(cj), "unmatched:", miss[:40])
agk = {key(u): r for r, u in zip(d.index, d.unit)}
CSRC = "State Bank of Pakistan, Agriculture Credit Data - District Wise (FY2023-24), farm sector, summed from holding classes."
CL = [("cr_farm", "Bank credit to farming", None, "Rs billion a year (FY2023-24)", 2),
      ("cr_small", "Farm credit going to subsistence holdings", None, "% of farm credit (FY2023-24)", 1)]
for code, lab, hb, unit, dp in CL:
    D["inds"][code] = {"label": lab, "src": "SBP agriculture credit", "theme": "Agriculture", "hb": hb, "unit": unit, "rural": False,
                       "noN": True, "orig": CSRC, "tier": "official", "check": "Bank loans disbursed in the district during the year, by where the branch sits."}
    D["prov"][code] = {}
for i, r in cj.items():
    x = c24.loc[r]; a = agk.get(key(x.district))
    vals = {"cr_farm": x.farm / 1000, "cr_small": 100 * x.subs / x.farm if x.farm else None}
    if a is not None:
        vals["cr_acre"] = 1e6 * x.farm / d.at[a, "cultivated_area_ac"]
        vals["cr_reach"] = 100 * x.borrowers / d.at[a, "farms"] if x.borrowers else None
    for code, lab, hb, unit, dp in CL:
        v = vals.get(code)
        if v is not None and pd.notna(v): D["vals"][str(i)][code] = [round(float(v), dp), 99999]
tot = cr.groupby("fiscal_year").farm_disbursed_mn.sum()
D["prov"]["cr_farm"] = {"Pakistan": round(float(tot["2023-24"]) / 1000, 1)}
json.dump(D, open(DJ, "w"), separators=(",", ":"), ensure_ascii=False)
print("credit total by FY (Rs bn):", (tot / 1000).round(0).to_dict())
