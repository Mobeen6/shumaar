"""Build tehsils.json: PBS Digital Census 2023 tehsil boundaries (simplified with mapshaper, 6%) joined to
Census 2023 tehsil measures (tools/data/census23_tehsil.csv: PBS Population and Housing Census 2023 tehsil
tables 1, 5, 12, 20, 22, 23 and 24, as tabulated by the Pakistan Data Atlas; shares computed from counts).
Run: python3 tools/build/tehsils.py
"""
import json, pandas as pd
j = json.load(open("tools/data/tehsils_2023.geojson")); d = pd.read_csv("tools/data/census23_tehsil.csv").set_index("dds_id")
M = ["pop", "grow", "hh", "dens", "sexr", "urb", "lit", "litf", "gap", "kids", "old60", "pacca", "elec", "solar", "wood", "water", "notoil"]
def tc(s):
    s = str(s).title().replace(" Sub-Division", " Sub-division").replace(" Sub-Tehsil", " Sub-tehsil")
    for w in [" Tehsil", " Taluka", " Sub-division", " Sub-tehsil", " District"]: s = s.replace(w, "")
    return s.strip()
P = {"BALOCHISTAN": "Balochistan", "KHYBER PAKHTUNKHWA": "Khyber Pakhtunkhwa", "PUNJAB": "Punjab", "SINDH": "Sindh",
     "ISLAMABAD": "Islamabad ICT", "ISLAMABAD CAPITAL TERRITORY": "Islamabad ICT"}
def rw(g):  # d3 wants clockwise outer rings; mapshaper writes RFC 7946 (anticlockwise)
    if g["type"] == "Polygon": g["coordinates"] = [r[::-1] for r in g["coordinates"]]
    elif g["type"] == "MultiPolygon": g["coordinates"] = [[r[::-1] for r in p] for p in g["coordinates"]]
    return g
feats = []
for f in j["features"]:
    pr = f["properties"]; i = pr["dds_id"]
    q = {"id": i, "n": tc(pr["n"]), "d": tc(pr["d"]), "p": P.get(pr["p"], pr["p"].title()), "t": pr["n"].split()[-1].title() if pr["n"] else ""}
    if i in d.index:
        for m in M:
            v = d.at[i, m]
            if pd.notna(v): q[m] = round(float(v), 2 if m == "hh" else (0 if m in ("pop", "dens") else 1))
    feats.append({"type": "Feature", "properties": q, "geometry": rw(f["geometry"])})
open("tehsils.json", "w").write(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
print(len(feats), "tehsils")
