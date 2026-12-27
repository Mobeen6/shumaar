"""Build tehsils.json for the tehsil map: OCHA COD-AB tehsil boundaries (admin level 4, HDX cod-ab-pak) joined to
PBS Census 2023 tehsil figures by tools/build/tehsil_join.py (tools/data/tehsils_2023.geojson). Where a 2023
tehsil has no boundary of its own in OCHA's set, it is shown combined with its neighbours ("of" lists them).
Geometry is simplified here (shapely) and outer rings made clockwise, as d3 expects.
Run: python3 tools/build/tehsil_join.py && python3 tools/build/tehsils.py"""
import json
from shapely.geometry import shape, mapping
from shapely.geometry.polygon import orient
from shapely.geometry import Polygon, MultiPolygon
j = json.load(open("tools/data/tehsils_2023.geojson"))
M = ["pop", "grow", "hh", "dens", "sexr", "urb", "lit", "litf", "gap", "kids", "old60", "pacca", "elec", "solar", "wood", "water", "notoil"]
P = {"Balochistan": "Balochistan", "Khyber Pakhtunkhwa": "Khyber Pakhtunkhwa", "Punjab": "Punjab", "Sindh": "Sindh",
     "Islamabad Capital Territory": "Islamabad ICT"}
T = {"tehsil": "Tehsil", "taluka": "Taluka", "sub-division": "Sub-division", "sub-tehsil": "Sub-tehsil", "combined": "Combined"}
def rnd(c): return [round(c[0], 4), round(c[1], 4)]
def geom(g):
    s = shape(g).buffer(0).simplify(0.006, preserve_topology=True)
    polys = [s] if isinstance(s, Polygon) else list(getattr(s, "geoms", []))
    polys = [orient(p, sign=-1.0) for p in polys if isinstance(p, Polygon) and p.area > 1e-6]  # clockwise exteriors for d3
    out = [[[rnd(c) for c in p.exterior.coords]] + [[rnd(c) for c in r.coords] for r in p.interiors] for p in polys]
    return {"type": "MultiPolygon", "coordinates": out} if len(out) > 1 else {"type": "Polygon", "coordinates": out[0]}
feats = []
for f in j["features"]:
    pr = f["properties"]
    q = {"id": pr["pc"], "n": pr["n"], "d": pr["d"], "p": P.get(pr["p"], pr["p"]), "t": T.get(pr["t"], pr["t"].title())}
    if pr.get("of"): q["of"] = [o.replace(" Tehsil", "").replace(" Taluka", "").replace(" Sub-Division", "") for o in pr["of"]]
    for m in M:
        v = pr.get(m)
        if v is not None: q[m] = round(float(v), 2 if m == "hh" else (0 if m in ("pop", "dens") else 1))
    feats.append({"type": "Feature", "properties": q, "geometry": geom(f["geometry"])})
open("tehsils.json", "w").write(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))
print(len(feats), "tehsils")
