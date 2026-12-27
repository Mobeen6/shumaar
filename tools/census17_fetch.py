"""Fetch PBS Census 2017 district tables 33 (walls/roofs), 35 (water, cooking fuel, lighting) and 37 (kitchen, bath,
latrine) as PDFs from pbs.gov.pk and keep their text (pdftotext -layout) in data_raw/census17/<district><table>.txt.
District codes 001-135 are PBS's 2017 codes."""
import os, subprocess, urllib.request
D = "data_raw/census17"; os.makedirs(D, exist_ok=True)
HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36", "Accept": "application/pdf,*/*"}
ok = bad = 0
for c in range(1, 136):
    for t in ("01", "33", "35", "37"):
        n = f"{c:03d}{t}"; out = f"{D}/{n}.txt"
        if os.path.exists(out): continue
        u = f"https://www.pbs.gov.pk/sites/default/files/population/2017/results/{n}.pdf"
        try:
            b = urllib.request.urlopen(urllib.request.Request(u, headers=HDR), timeout=60).read()
            if b[:4] != b"%PDF": raise ValueError("not a pdf")
            open("/tmp/t.pdf", "wb").write(b)
            txt = subprocess.run(["pdftotext", "-layout", "/tmp/t.pdf", "-"], capture_output=True, text=True).stdout
            open(out, "w").write(txt); ok += 1
        except Exception as e:
            bad += 1; print("fail", n, e, flush=True)
print("fetched", ok, "failed", bad)
