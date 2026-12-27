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
