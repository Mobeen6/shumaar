"""Agricultural Census 2024 district figures from PBS's own Excel tables (data_raw/agcensus24/, linked from
pbs.gov.pk/agriculture-census/): Punjab TABLE<n>.xlsx, Sindh sind_tab_<n>.xlsx, and the TABLE-<n> / Table-<n>
sets for Khyber Pakhtunkhwa and Balochistan (identified by the province named in each file).
Writes tools/data/agcensus24_district.csv with the columns agri.py reads.
Tables: 1.1 farms, farm and cultivated area by size; 1.3 tenure; 1.9 farms by sex of operator; 4.2 irrigation;
6.1 cropped area; 6.9 wheat area; 7.1 livestock; 8.1 tractors; 8.11 tubewells by power."""
import glob, os, re, openpyxl, pandas as pd
A = "data_raw/agcensus24"
SETS = {"Punjab": "TABLE{t}.xlsx", "Sindh": "sind_tab_{t}.xlsx", "X1": "TABLE-{t}.xlsx", "X2": "Table-{t}.xlsx"}
UNIT = re.compile(r"^(.*?)(\s+(DISTRICT|DIVISION|AGENCY|PROVINCE))?\s*$")
PROVS = ["PUNJAB", "SINDH", "KHYBER PAKHTUNKHWA", "BALOCHISTAN"]

def rows(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    for r in ws.iter_rows(values_only=True):
        r = [c for c in r if c is not None and c != ""]
        if r: yield r
def isunit(s):
    s = str(s).strip().upper()
    return bool(re.search(r"(DISTRICT|DIVISION|AGENCY|TERRITORY)$", s)) or s in PROVS or s in ("KPK", "KP", "KHYBER PAKHTUNKHWA PROVINCE")
def block(path, labels=("TOTAL",)):
    """{unit: {label: [values]}} for tables laid out as a unit heading followed by TOTAL / size-class rows."""
    out, cur = {}, None
    for r in rows(path):
        if isinstance(r[0], str) and isunit(r[0]) and not any(isinstance(x, (int, float)) for x in r[1:]): cur = r[0].strip().upper(); out[cur] = {}; continue
        if cur and isinstance(r[0], str) and r[0].strip().upper() in labels and all(isinstance(x, (int, float)) for x in r[1:3]):
            out[cur].setdefault(r[0].strip().upper(), [float(x) for x in r[1:] if isinstance(x, (int, float))])
    return out
def admin(path):
    """{unit: [values]} for tables with the unit name and its numbers on one row."""
    out = {}
    for r in rows(path):
        if isinstance(r[0], str) and isunit(r[0]) and len(r) > 2 and all(isinstance(x, (int, float)) for x in r[1:3]):
            out.setdefault(r[0].strip().upper(), [float(x) for x in r[1:] if isinstance(x, (int, float))])
    return out

rec = {}
def put(u, k, v):
    rec.setdefault(u, {})[k] = v
for key, pat in SETS.items():
    f = lambda t: os.path.join(A, pat.format(t=t))
    if not os.path.exists(f("1.1")): print("missing set", key); continue
    t11 = block(f("1.1"), ("TOTAL", "UNDER 1.0", "1.0 TO UNDER 2.5"))
    prov = next(iter(t11))
    for u, d in t11.items():
        if "TOTAL" not in d: continue
        put(u, "prov", prov); put(u, "farms", d["TOTAL"][0]); put(u, "farm_area_ac", d["TOTAL"][2]); put(u, "cultivated_area_ac", d["TOTAL"][4])
        put(u, "farms_under1", d.get("UNDER 1.0", [None])[0]); put(u, "farms_1_to_2_5", d.get("1.0 TO UNDER 2.5", [None])[0])
    for u, d in block(f("1.3")).items():
        v = d.get("TOTAL")
        if v: put(u, "farms_owner_cum_tenant", v[4]); put(u, "farms_tenant", v[6])
    for u, d in block(f("1.9")).items():
        v = d.get("TOTAL")
        if v: put(u, "farms_female", v[3])
    for u, d in block(f("4.2")).items():
        v = d.get("TOTAL")  # total cultivated, irrigated total, canal only, canal+tubewell, tubewell only, ...
        if v: put(u, "irrigated_area_ac", v[1]); put(u, "irrig_canal_only_ac", v[2]); put(u, "irrig_tubewell_only_ac", v[4])
    for u, d in block(f("6.1")).items():
        v = d.get("TOTAL")
        if v: put(u, "cropped_area_ac", v[0])
    for u, d in block(f("6.9")).items():
        v = d.get("TOTAL")
        if v: put(u, "wheat_area_ac", v[3])
    for u, v in admin(f("7.1")).items(): put(u, "cattle", v[0]); put(u, "buffaloes", v[1])
    for u, v in admin(f("8.1")).items(): put(u, "tractors", v[0])
    for u, v in admin(f("8.11")).items(): put(u, "tubewells", v[1]); put(u, "tubewells_solar", v[3])
    print(key, prov, len(t11), "units")

d = pd.DataFrame.from_dict(rec, orient="index"); d.index.name = "unit"; d = d.reset_index()
d["unit_level"] = ["province" if u in PROVS or "PROVINCE" in u or u in ("KPK", "KP") else "division" if u.endswith("DIVISION") else "district" for u in d.unit]
d["cropping_intensity_pct"] = (100 * d.cropped_area_ac / d.cultivated_area_ac).round(1)
# Districts whose farm counts look implausible against their land and population (city districts and a few
# thinly covered ones); left off the farm maps. Judged when the farming panel was built.
IMPL = ["AWARAN DISTRICT", "CHAGAI DISTRICT", "DUKI DISTRICT", "HARNAI DISTRICT", "KECH DISTRICT", "NUSHKI DISTRICT", "KHYBER DISTRICT",
        "MOHMAND DISTRICT", "HYDERABAD DISTRICT", "KARACHI CENTRAL DISTRICT", "KARACHI EAST DISTRICT", "KARACHI SOUTH DISTRICT",
        "KARACHI WEST DISTRICT", "KEAMARI DISTRICT", "KORANGI DISTRICT", "TANDO MUHAMMAD KHAN DISTRICT", "UMER KOT DISTRICT"]
d["farms_implausible"] = d.unit.isin(IMPL)
# Pakistan = the four provinces (Islamabad, 0.15% of farms, is not in PBS's provincial table sets)
pk = d[d.unit_level == "province"].drop(columns=["unit", "unit_level", "prov", "farms_implausible", "cropping_intensity_pct"]).sum()
pk["unit"], pk["unit_level"] = "PAKISTAN", "country"; pk["cropping_intensity_pct"] = round(100 * pk.cropped_area_ac / pk.cultivated_area_ac, 1)
d = pd.concat([d, pk.to_frame().T], ignore_index=True)
d.to_csv("tools/data/agcensus24_district.csv", index=False)
print(d.unit_level.value_counts().to_dict())
print(d[d.unit_level == "province"][["unit", "farms", "farm_area_ac", "cultivated_area_ac", "cropping_intensity_pct", "tractors", "cattle"]].to_string())
