"""Census 2017 housing and amenity layers (and 2017 -> 2023 change where definitions match), from the PBS district
reports fetched by tools/census17_fetch.py (data_raw/census17/<code>.txt, pdftotext of District<code>_Combined.pdf).

Tables used, district "ALL LOCALITIES" block, TOTAL column (housing units): 33 (outer walls, roofs), 35 (drinking
water, cooking fuel, lighting), 37 (kitchen, bathroom, latrine). Shares are computed here from counts.
Comparable with Census 2023: electricity as main lighting, firewood for cooking, no latrine. 2017 only: walls of
baked brick/block/stone, RCC/RBC roof, water inside the home, gas for cooking (2017 counts piped gas and LPG
together), no bathroom, no kitchen.
Join to 2023 polygons: same rule as census17.py (same name, PBS 2017 population on 2023 boundaries within 1%)."""
import json, re, glob, pandas as pd
DJ, GJ = "districts.json", "districts.geojson"
D = json.load(open(DJ)); G = json.load(open(GJ)); c = pd.read_csv("tools/data/census23_districts.csv.gz")
num = lambda s: float(s.replace(",", "")) if s not in ("-", "") else 0.0

def block(lines, start_pat, stop_pat):
    """lines of the first ALL LOCALITIES block after the table heading, until RURAL/URBAN/next table."""
    i = next(k for k, l in enumerate(lines) if re.search(start_pat, l))
    j = next(k for k in range(i, len(lines)) if re.match(r"\s*(ALL LOCALITIES|OVERALL|ALL)(\s|$)", lines[k]))
    out = []
    for l in lines[j:]:
        s = l.strip()
        if re.match(r"(RURAL|URBAN)\b", s) or re.search(stop_pat, l): break
        out.append(l)
    return out  # keeps the ALL LOCALITIES line: in shifted reports it carries the first row's numbers
HEADS = {"WALL", "ROOF", "SOURCE OF DRINKING WATER", "COOKING FUEL USED", "SOURCE OF LIGHTING", "KITCHEN", "BATHROOM", "LATRINE"}
NUMRE = r"\s{2,}([\d,\-]+(?:\s+[\d,.\-]+)*)\s*$"
def rows(bl, first=None):
    """(section, label, total). Labels and number lines are paired in order, so reports that pdftotext shifted by a
    row or two (numbers above their labels) still line up; the TOTAL column is the 4th number."""
    labs, nums = [], []
    for l in bl:
        m = re.search(NUMRE, l); lab = re.sub(NUMRE, "", l).strip() if m else l.strip()
        if m and len(m.group(1).split()) >= 4: nums.append(m.group(1).split())
        if lab and re.fullmatch(r"[A-ZÓ][A-ZÓ /.\-()]*", lab) and lab not in ("ALL LOCALITIES", "OVERALL", "ALL"): labs.append(lab)
    sec, out, k = None, [], 0
    for lab in labs:
        if lab in HEADS: sec = lab; continue
        if k >= len(nums): break
        out.append((sec, lab, num(nums[k][3]))); k += 1
    return out

recs = []
for f in sorted(glob.glob("data_raw/census17/*.txt")):
    L = open(f).read().splitlines()
    try:
        t1 = next(l for l in L if re.match(r"\s*[A-Z .\-]+ (DISTRICT|AGENCY|PROTECTED AREA)\s+[\d,]+", l))
        name = re.match(r"\s*([A-Z .\-]+?) (DISTRICT|AGENCY|PROTECTED AREA)", t1).group(1).title()
        nums = re.findall(r"[\d,.]+", re.split(r"DISTRICT|AGENCY|PROTECTED AREA", t1)[-1])
        pop = num(nums[1])  # area, all sexes, ...
        r33 = rows(block(L, r"TABLE\s*-?\s*33\b", r"TABLE\s*-?\s*34\b"))
        r35 = rows(block(L, r"TABLE\s*-?\s*35\b", r"TABLE\s*-?\s*36\b"))
        r37 = rows(block(L, r"TABLE\s*-?\s*37\b", r"TABLE\s*-?\s*38\b"))
    except StopIteration:
        print("skip", f); continue
    g = lambda R, sec, lab: sum(t for s, l, t in R if (sec is None or s == sec) and l.startswith(lab))
    tot = g(r33, None, "TOTAL")
    if not tot: print("no total", f); continue
    rec = dict(code=f[-7:-4], name=name, pop=pop, hu=tot,
               brick=g(r33, "WALL", "BAKED BRICKS"), rcc=g(r33, "ROOF", "RCC"),
               wat_in=g(r35, "SOURCE OF DRINKING WATER", "INSIDE"), wood=g(r35, "COOKING FUEL USED", "WOOD"),
               gas=g(r35, "COOKING FUEL USED", "GAS"), elec=g(r35, "SOURCE OF LIGHTING", "ELECTRICITY"),
               kit_no=g(r37, "KITCHEN", "NONE"), bath_no=g(r37, "BATHROOM", "NONE"), lat_no=g(r37, "LATRINE", "NONE"))
    tot35 = g(r35, None, "TOTAL"); tot37 = g(r37, None, "TOTAL")
    rec["tot35"], rec["tot37"] = tot35 or tot, tot37 or tot
    recs.append(rec)
a = pd.DataFrame(recs); print(len(a), "district reports parsed")

# province of each 2017 district, from the 2017 district list
c17 = pd.read_csv("tools/data/census17_districts.csv")
norm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(district|agency)\b", "", str(s).lower()))
PV = {"KHYBER PAKTUNKHWA": "Khyber Pakhtunkhwa", "FATA": "Khyber Pakhtunkhwa", "PUNJAB": "Punjab", "SINDH": "Sindh",
      "BALOCHISTAN": "Balochistan", "ISLAMABAD CAPITAL TERRITORY": "Islamabad ICT"}
pv17 = {norm(r.district_2017): PV.get(r.province_2017) for r in c17.itertuples()}
pv17.update({"malakand": "Khyber Pakhtunkhwa", "kashmore": "Sindh"})
pop17 = {norm(r.district_2017): r.pop_2017 for r in c17.itertuples()}
a["k"] = a.name.map(norm); a["pv"] = [pv17.get(k) or ("Khyber Pakhtunkhwa" if k.startswith("tribalarea") else None) for k in a.k]
# a district's population in its report should match the 2017 list; flags parsing slips
bad = a[[abs(r.pop / pop17.get(r.k, r.pop) - 1) > 0.001 for r in a.itertuples()]]
if len(bad): print("population mismatch (check):", bad[["code", "name", "pop"]].to_dict("records")[:8])
print("no province for:", a[a.pv.isna()].name.tolist())

# shares
SH = {"brick": ("hu",), "rcc": ("hu",), "wat_in": ("tot35",), "wood": ("tot35",), "gas": ("tot35",), "elec": ("tot35",),
      "kit_no": ("tot37",), "bath_no": ("tot37",), "lat_no": ("tot37",)}
for k, (den,) in SH.items(): a[k + "_p"] = 100 * a[k] / a[den]
print(a[["name", "brick_p", "rcc_p", "wat_in_p", "wood_p", "gas_p", "elec_p", "bath_no_p", "lat_no_p"]].describe().round(1).to_string())

# join to unchanged 2023 polygons
bypop = {int(r.population_2023): r.Index for r in c.itertuples()}
BYNAME = {"Chitral Upper": "Upper Chitral", "Kohistan Lower": "Lower Kohistan", "Kohistan Upper": "Upper Kohistan", "Shaheed Sikandarabad": "Surab"}
idx = {}
for i, f in enumerate(G["features"]):
    v = D["vals"][str(i)].get("c_pop")
    if v and int(v[0]) in bypop: idx[i] = bypop[int(v[0])]
    elif f["properties"]["n"] in BYNAME: idx[i] = int(c.index[c.district == BYNAME[f["properties"]["n"]]][0])
c["k"] = c.district.map(norm); row23 = {r.k: r.Index for r in c.itertuples()}
join = {}
for r in a.itertuples():
    j = row23.get(r.k)
    if j is None or abs(c.at[j, "population_2017"] / r.pop - 1) > 0.01: continue
    for i, jj in idx.items():
        if jj == j: join[i] = r.Index
print("joined to unchanged 2023 polygons:", len(join))

def prov(k, den):
    out = {p: round(100 * g[k].sum() / g[den].sum(), 1) for p, g in a.groupby("pv")}
    out["Pakistan"] = round(100 * a[k].sum() / a[den].sum(), 1); return out
SRC = "Pakistan Population and Housing Census 2017, district reports (PBS, District Combined PDFs), tables 33, 35 and 37; shares of housing units computed here from counts."
L = [  # key, den, label, theme, hb, 2023 layer or None
    ("elec", "tot35", "Electricity as main lighting", "Infrastructure", False, "c_elec"),
    ("wood", "tot35", "Cooking with firewood", "Climate", True, "c_wood"),
    ("lat_no", "tot37", "No toilet at home", "Health", True, "c_notoil"),  # codes: c17_notoil / ch_notoil
    ("brick", "hu", "Outer walls of baked brick, block or stone", "Living standards", False, None),
    ("rcc", "hu", "Concrete (RCC/RBC) roof", "Living standards", False, None),
    ("wat_in", "tot35", "Drinking water source inside the home", "Infrastructure", False, None),
    ("gas", "tot35", "Gas for cooking (piped or LPG)", "Infrastructure", False, None),
    ("bath_no", "tot37", "No bathroom", "Living standards", True, None),
    ("kit_no", "tot37", "No kitchen", "Living standards", True, None),
]
for k, den, lab, th, hb, c23 in L:
    ck = {"elec": "elec", "wood": "wood", "lat_no": "notoil"}.get(k)
    code = ("c17_" + ck) if c23 else "h17_" + k
    D["inds"][code] = {"label": lab + " (Census 2017)", "src": "Census 2017", "theme": th, "hb": hb, "unit": "% of housing units",
                       "rural": False, "noN": True, "orig": SRC, "tier": "official",
                       "check": "Only districts whose boundaries did not change by 2023 are shown."}
    D["prov"][code] = prov(k, den)
    for i, r in join.items(): D["vals"][str(i)][code] = [round(float(a.at[r, k + "_p"]), 1), 99999]
    if c23:
        ch = "ch_" + ck
        D["inds"][ch] = {"label": lab + ", change 2017-23", "src": "Census 2017 and 2023", "theme": th, "hb": hb, "unit": "points",
                         "rural": False, "noN": True, "orig": SRC + " Census 2023 district results (PBS).", "tier": "official", "chg": True,
                         "check": "Census 2023 minus Census 2017, for districts whose boundaries did not change."}
        p23 = D["prov"].get(c23, {})
        D["prov"][ch] = {p: round(p23[p] - v, 1) for p, v in D["prov"][code].items() if isinstance(p23.get(p), (int, float))}
        for i, r in join.items():
            v23 = D["vals"][str(i)].get(c23)
            if v23 and v23[0] is not None: D["vals"][str(i)][ch] = [round(v23[0] - a.at[r, k + "_p"], 1), 99999]
json.dump(D, open(DJ, "w"), separators=(",", ":"), ensure_ascii=False)
a.drop(columns=["k"]).to_csv("tools/data/census17_housing.csv", index=False)
print({k: D["prov"][("c17_" + {"elec": "elec", "wood": "wood", "lat_no": "notoil"}[k]) if c23 else "h17_" + k]["Pakistan"] for k, den, lab, th, hb, c23 in L})
