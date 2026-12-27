"""District greenhouse gas emissions from EDGAR (JRC, EDGAR_2026_GHG, GWP-100 AR5, CC BY 4.0).
Downloads the 0.1-degree yearly grid maps (t CO2e per cell), and sums the cells whose centres fall in each district
polygon of districts.geojson. Totals and four sector groups, for a few years. Output: data_raw/edgar/district_ghg.csv"""
import io, os, sys, zipfile, urllib.request, json, numpy as np
import xarray as xr
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
B = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/EDGAR/datasets/EDGAR_2026_GHG/GWP_100_AR5_GHG"
YEARS = [2015, 2020, 2025]
SECT = {"TOTALS": "TOTALS", "ENE": "power", "IND": "industry", "ENF": "livestock", "MNM": "livestock", "AGS": "farm soils",
        "AWB": "farm soils", "RCO": "buildings", "TRO": "road transport"}
os.makedirs("data_raw/edgar", exist_ok=True)
G = json.load(open("districts.geojson"))
polys = [shape(f["geometry"]) for f in G["features"]]
tree = STRtree(polys)
def grid(sec, y):
    u = f"{B}/{sec}/emi_nc/EDGAR_2026_GHG_GWP_100_AR5_GHG_{y}_{sec}_emi_nc.zip"
    import time, subprocess
    for k in range(4):
        out = subprocess.run(["curl", "-sSL", "--retry", "3", "-A", "Mozilla/5.0", "-o", "/tmp/e.zip", "-w", "%{http_code} %{url_effective}", u], capture_output=True, text=True)
        b = open("/tmp/e.zip", "rb").read() if os.path.exists("/tmp/e.zip") else b""
        if b[:2] == b"PK": break
        print("retry", k, out.stdout, out.stderr[:200], flush=True); time.sleep(60 * (k + 1)) if k < 3 else None
    if b[:2] != b"PK": raise ValueError(f"not a zip: {out.stdout}")
    z = zipfile.ZipFile(io.BytesIO(b)); nc = [n for n in z.namelist() if n.endswith(".nc")][0]
    open("/tmp/e.nc", "wb").write(z.read(nc))
    ds = xr.open_dataset("/tmp/e.nc"); v = [k for k in ds.data_vars][0]
    da = ds[v].sel(lat=slice(23.5, 37.2), lon=slice(60.8, 77.9))
    return da
cell = None; rows = []
for y in YEARS:
    for sec, grp in SECT.items():
        try: da = grid(sec, y)
        except Exception as e:
            print("fail", sec, y, e, flush=True)
            if cell is None: sys.exit("EDGAR server not serving files; stopping")
            continue
        if cell is None:
            lat, lon = da.lat.values, da.lon.values; cell = {}
            for i, la in enumerate(lat):
                for j, lo in enumerate(lon):
                    hit = tree.query(Point(lo, la), predicate="within")
                    if len(hit): cell[(i, j)] = int(hit[0])
        a = np.nan_to_num(da.values); tot = {}
        for (i, j), d in cell.items(): tot[d] = tot.get(d, 0) + float(a[i, j])
        for d, t in tot.items(): rows.append((d, y, sec, grp, round(t / 1000, 1)))  # kt CO2e
        print(y, sec, round(sum(tot.values()) / 1e6, 1), "Mt", flush=True)
with open("data_raw/edgar/district_ghg.csv", "w") as f:
    f.write("district_index,year,sector,group,kt_co2e\n")
    for r in rows: f.write(",".join(map(str, r)) + "\n")
print("rows", len(rows))
