"""Join PBS Census 2023 tehsil figures (tools/data/census23_tehsil_pbs.csv) to OCHA COD-AB tehsil boundaries
(admin level 4, pak_admin4.geojson from data_raw/ocha_cod_ab/pak_admin_boundaries.geojson.zip, HDX cod-ab-pak).
Writes tools/data/tehsils_2023.geojson (polygons with the PBS figures) and tools/data/tehsil_join_report.csv.
Matching: district by name (with aliases), then tehsil by name within the district (exact, then close spelling)."""
import json, re, zipfile, io, difflib, pandas as pd
Z = "data_raw/ocha_cod_ab/pak_admin_boundaries.geojson.zip"
g = json.load(io.TextIOWrapper(zipfile.ZipFile(Z).open("pak_admin4.geojson"), "utf8"))
b = pd.read_csv("tools/data/census23_tehsil_pbs.csv")
c23 = pd.read_csv("tools/data/census23_districts.csv.gz")
nd = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\bdistrict\b", "", str(s).lower()))
DALIAS = {"centralkarachi": "karachicentral", "eastkarachi": "karachieast", "southkarachi": "karachisouth", "westkarachi": "karachiwest",
          "korangikarachi": "korangi", "malirkarachi": "malir", "chitrallower": "lowerchitral", "chitralupper": "upperchitral",
          "dikhan": "deraismailkhan", "dirlower": "lowerdir", "dirupper": "upperdir", "kohistanlower": "lowerkohistan",
          "kohistanupper": "upperkohistan", "southwaziristanlower": "southwaziristan", "southwaziristanupper": "southwaziristan",
          "tandoallahyar": "tandoahyar", "murree": "rawalpindi", "hub": "lasbela", "ustamohammad": "jaffarabad"}
# 2023 districts that OCHA still draws inside their parent district
PALIAS = {"keamari": "karachiwest"}
STRIP = r"\b(tehsil|taluka|sub-division|sub-tehsil|sub division|subdivision|district)\b"
nt = lambda s: re.sub(r"[^a-z]", "", re.sub(STRIP, "", str(s).lower()))
# PBS's Excel drops "ll" pairs in some names (KALLAR KAHAR -> KAR KAHAR, ALLAI -> AI): compare with "ll" removed too
nll = lambda s: re.sub(r"a?ll[a]?", "", s)
b["kd"] = b.district.map(nd).replace(PALIAS); b["kn"] = b.unit.map(nt)
feats = g["features"]; rep = []
for f in feats:
    p = f["properties"]; f["_kd"] = DALIAS.get(nd(p["adm3_name"]), nd(p["adm3_name"])); f["_kn"] = nt(p["adm4_name"])
bykd = {}
for i, f in enumerate(feats): bykd.setdefault(f["_kd"], []).append(i)
# PBS unit -> OCHA tehsil name, where the names differ or a 2023 tehsil was split off an older one (several PBS
# units then add up into the older polygon). Keys: normalised PBS district|unit.
UALIAS = {"deraghazikhan|taunsa": "taunsasharif", "deraghazikhan|kohesuleman": "kohesulemandeexcldarea", "jhang|hazari": "atharahazari",
          "khushab|nowshera": "naushera", "bajaur|kharbajaur": "khar", "batagram|ai": "allai", "jamshoro|sehwan": "sehwansharif",
          "badin|golarchisfrahu": "shaheedfazilrahu", "deraismailkhan|deraismailkhan": "dikhan", "orakzai|central": "centralorakzai",
          "orakzai|lower": "lowerorakzai", "orakzai|upper": "upperorakzai", "mohmand|ambarutmankhel": "ambar", "mohmand|yakeghund": "ekkaghund",
          "kolaipalaskohistan|battaira": "batairakolai", "buner|mandanr": "totalimandanr", "kech|turbat": "kechturbat", "kech|bulaida": "buleda",
          "bahawalpur|bahawalpurcity": "bahawalpur", "bahawalpur|bahawalpursaddar": "bahawalpur", "gujranwala|gujranwalacity": "gujranwala",
          "gujranwala|gujranwalasaddar": "gujranwala", "quetta|": None, "chakwal|lawa": "talagang", "muzaffargarh|chowksarwarshaheed": "muzaffargarh",
          "lahore|modeltown": "lahorecity", "lahore|shalimar": "lahorecity", "lahore|raiwind": "lahorecantt"}
assign = {}  # OCHA feature index -> list of PBS row indices
for r in b.itertuples():
    cand = bykd.get(r.kd, []); key = f"{r.kd}|{r.kn}"
    want = UALIAS.get(key, r.kn)
    hit = next((i for i in cand if feats[i]["_kn"] == want), None); how = "exact" if want == r.kn else "alias"
    if hit is None: hit = next((i for i in cand if nll(feats[i]["_kn"]) == nll(r.kn) and r.kn), None); how = "ll"
    if hit is None and cand:
        sc = sorted(((difflib.SequenceMatcher(None, feats[i]["_kn"], r.kn).ratio(), i) for i in cand), reverse=True)
        if sc[0][0] >= 0.8: hit = sc[0][1]; how = f"close {sc[0][0]:.2f}"
    if hit is not None: assign.setdefault(hit, []).append(r.Index)
    rep.append({"district": r.district, "unit": r.unit, "ocha": feats[hit]["properties"]["adm4_name"] if hit is not None else "", "how": how if hit is not None else "none"})
match = {i: rows for i, rows in assign.items()}
# Where newer tehsils have no polygon of their own (Karachi's 2023 sub-divisions, Peshawar's tehsils, Quetta...),
# the district's remaining OCHA polygons are merged and given the district's remaining units, added together.
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
matched_rows = {k for v in assign.values() for k in v}
merged = []
for kd, idxs in bykd.items():
    free = [i for i in idxs if i not in assign]
    rows = [r.Index for r in b.itertuples() if r.kd == kd and r.Index not in matched_rows]
    if free and rows and any(b.at[k, "unit_type"] != "sub-tehsil" for k in rows):  # new sub-tehsils alone are pieces carved out of mapped units
        geom = mapping(unary_union([shape(feats[i]["geometry"]).buffer(0) for i in free]))
        merged.append((free, rows, geom))
        for k in rows: rep[k]["how"] = "merged"; rep[k]["ocha"] = " + ".join(feats[i]["properties"]["adm4_name"] for i in free)
# Islamabad: one tehsil, the whole district
isl = [i for i, f in enumerate(feats) if f["properties"]["adm1_name"] == "Islamabad"]
out = []
COLS = ["pop", "grow", "hh", "dens", "sexr", "urb", "lit", "litf", "gap", "kids", "old60", "pacca", "elec", "solar", "wood", "water", "notoil"]
def agg(rows):
    x = b.loc[rows]; w = x["pop"]; hh = x["pop"] / x["hh"]
    o = {"pop": float(w.sum()), "dens": float(w.sum() / x.area.sum()), "hh": float(w.sum() / hh.sum())}
    o["grow"] = float(100 * ((w.sum() / x.pop17.sum()) ** (1 / 5.96) - 1)) if x.pop17.sum() else None
    for k in ["sexr", "urb", "lit", "litf", "gap", "kids", "old60"]:
        ok = x[k].notna()
        if ok.any(): o[k] = float((x.loc[ok, k] * w[ok]).sum() / w[ok].sum())
    for k in ["pacca", "elec", "solar", "wood", "water", "notoil"]:
        ok = x[k].notna()
        if ok.any(): o[k] = float((x.loc[ok, k] * hh[ok]).sum() / hh[ok].sum())
    return o
for i, rows in match.items():
    f = feats[i]; r = b.loc[rows[0]]
    nm = f["properties"]["adm4_name"] if len(rows) > 1 else r.unit.title().replace(" Tehsil", "").replace(" Taluka", "").replace(" Sub-Division", "").replace("Sub-Division ", "").replace(" Sub-Tehsil", "").replace("Sub-Tehsil ", "")
    props = {"n": nm, "t": r.unit_type, "d": r.district.title().replace(" District", ""), "p": r.province.title(), "pc": f["properties"]["adm4_pcode"]}
    if len(rows) > 1: props["of"] = [b.at[k, "unit"].title() for k in rows]
    vals = agg(rows) if len(rows) > 1 else {k: r[k] for k in COLS}
    for k in COLS:
        v = vals.get(k)
        if v is not None and pd.notna(v): props[k] = round(float(v), 2)
    out.append({"type": "Feature", "properties": props, "geometry": f["geometry"]})
for free, rows, geom in merged:
    r = b.loc[rows[0]]; vals = agg(rows)
    props = {"n": r.district.title().replace(" District", "") + (": " + str(len(rows)) + " areas combined" if len(rows) > 1 else ": " + r.unit.title()),
             "t": "combined" if len(rows) > 1 else r.unit_type, "d": r.district.title().replace(" District", ""), "p": r.province.title(),
             "pc": "+".join(feats[i]["properties"]["adm4_pcode"] for i in free), "of": [b.at[k, "unit"].title() for k in rows]}
    for k in COLS:
        v = vals.get(k)
        if v is not None and pd.notna(v): props[k] = round(float(v), 2)
    out.append({"type": "Feature", "properties": props, "geometry": geom})
used = set(match) | {i for free, _, _ in merged for i in free}
if isl:
    x = c23[c23.district.str.contains("Islamabad", case=False)].iloc[0]
    props = {"n": "Islamabad", "t": "tehsil", "d": "Islamabad", "p": "Islamabad Capital Territory", "pc": feats[isl[0]]["properties"]["adm4_pcode"],
             "pop": float(x.population_2023)}
    out.append({"type": "Feature", "properties": props, "geometry": feats[isl[0]]["geometry"]})
json.dump({"type": "FeatureCollection", "features": out}, open("tools/data/tehsils_2023.geojson", "w"), separators=(",", ":"))
R = pd.DataFrame(rep); R.to_csv("tools/data/tehsil_join_report.csv", index=False)
print("PBS units", len(b), "on map", sum(len(v) for v in match.values()) + sum(len(m[1]) for m in merged), "polygons", len(out), R.how.str.split().str[0].value_counts().to_dict())
left = [f["properties"]["adm4_name"] + " / " + f["properties"]["adm3_name"] for i, f in enumerate(feats)
        if i not in used and f["properties"]["adm1_name"] in ("Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan")]
print("OCHA tehsils with no PBS match:", len(left), left[:60])
print("pop on map / PBS total: %.3f" % (sum(f["properties"].get("pop", 0) for f in out) / (b["pop"].sum() + 2363863)))
print("not on map:", R[R.how == "none"][["district", "unit"]].values.tolist())
