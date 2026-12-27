"""Fetch PBS Census 2017 district reports (all district tables in one PDF per district, codes 001-135) from
pbs.gov.pk/wp-content/uploads/2020/07/District<code>_Combined.pdf and keep their text (pdftotext -layout) in
data_raw/census17/<code>.txt. Tables 01, 33 (walls/roofs), 35 (water, lighting, cooking fuel) and 37 (kitchen, bath,
latrine) are parsed from these later by tools/build/census17_housing.py."""
import os, subprocess, urllib.request, time
D = "data_raw/census17"; os.makedirs(D, exist_ok=True)
HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
ok = bad = 0
for c in range(1, 136):
    code = f"{c:03d}"; out = f"{D}/{code}.txt"
    if os.path.exists(out) and os.path.getsize(out) > 1000: continue
    b = b""
    for host in ("https://www.pbs.gov.pk", "https://pbs.gov.pk"):
        u = f"{host}/wp-content/uploads/2020/07/District{code}_Combined.pdf"
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers=HDR), timeout=120).read()
            if b[:4] == b"%PDF": break
        except Exception as e: print("fail", code, u, e, flush=True)
        b = b""
    if not b: bad += 1; continue
    open("/tmp/t.pdf", "wb").write(b)
    txt = subprocess.run(["pdftotext", "-layout", "/tmp/t.pdf", "-"], capture_output=True, text=True).stdout
    open(out, "w").write(txt); ok += 1; print(code, len(b) // 1024, "KB", txt.count("TABLE"), "table headings", flush=True)
    time.sleep(1)
print("fetched", ok, "failed", bad)

# --- Census 1998 "District at a Glance" sheets (PBS), linked from pbs.gov.pk/censusarchive/ -> data_raw/census98/<file>.txt
import re, urllib.parse
D98 = "data_raw/census98"; os.makedirs(D98, exist_ok=True)
try:
    html = urllib.request.urlopen(urllib.request.Request("https://www.pbs.gov.pk/censusarchive/", headers=HDR), timeout=120).read().decode("utf8", "ignore")
except Exception as e:
    html = ""; print("censusarchive fail", e)
links = sorted({urllib.parse.urljoin("https://www.pbs.gov.pk/", h) for h in re.findall(r'href="([^"]+?\.pdf)"', html, flags=re.I) if "wp-content/uploads" in h})
print("censusarchive pdf links:", len(links), flush=True)
g_ok = g_skip = 0
for u in links:
    name = re.sub(r"[^A-Za-z0-9_-]", "_", urllib.parse.unquote(u.rsplit("/", 1)[1])[:-4]); out = f"{D98}/{name}.txt"
    if os.path.exists(out): continue
    if re.search(r"District0\d\d_Combined|NCR|Table|Brief|contents|Socio", name, re.I): continue
    try:
        b = urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/%"), headers=HDR), timeout=60).read()
        if b[:4] != b"%PDF": continue
        open("/tmp/g.pdf", "wb").write(b)
        txt = subprocess.run(["pdftotext", "-layout", "/tmp/g.pdf", "-"], capture_output=True, text=True).stdout
        if not re.search(r"AT\s+A\s+GLANCE", txt, re.I): g_skip += 1; continue
        open(out, "w").write(f"SOURCE {u}\n" + txt); g_ok += 1
    except Exception as e: print("fail", u, e, flush=True)
    time.sleep(0.5)
print("1998 glance sheets fetched", g_ok, "not glance", g_skip)
