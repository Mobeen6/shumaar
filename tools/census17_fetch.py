"""Fetch PBS Census 2017 district tables 01, 33 (walls/roofs), 35 (water, cooking fuel, lighting) and 37 (kitchen,
bath, latrine) from pbs.gov.pk and keep their text (pdftotext -layout) in data_raw/census17/<district><table>.txt.
PBS lists each district's tables on /census-2017-district-wise/results/<code>; the PDF links are read from there."""
import os, re, subprocess, urllib.request, urllib.parse
D = "data_raw/census17"; os.makedirs(D, exist_ok=True)
HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36", "Accept": "text/html,application/pdf,*/*"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=HDR), timeout=60).read()
ok = bad = 0; shown = False
for c in range(1, 136):
    code = f"{c:03d}"; want = {t: f"{D}/{code}{t}.txt" for t in ("01", "33", "35", "37")}
    if all(os.path.exists(v) for v in want.values()): continue
    links = {}
    for page in (f"https://www.pbs.gov.pk/census-2017-district-wise/results/{code}", f"https://www.pbs.gov.pk/content/census-2017-district-wise/results/{code}"):
        try: html = get(page).decode("utf8", "ignore")
        except Exception as e: print("page fail", page, e, flush=True); continue
        for h in re.findall(r'href="([^"]+\.pdf)"', html, flags=re.I):
            u = urllib.parse.urljoin(page, h); m = re.search(r'(\d{3})(\d{2})\.pdf$', u)
            if m and m.group(1) == code: links[m.group(2)] = u
        if not shown: print("sample links", code, list(links.items())[:3], flush=True); shown = True
        if links: break
    for t, out in want.items():
        if os.path.exists(out): continue
        u = links.get(t) or f"https://www.pbs.gov.pk/sites/default/files/population/2017/results/{code}{t}.pdf"
        try:
            b = get(urllib.parse.quote(u, safe=":/?=&%"))
            if b[:4] != b"%PDF": raise ValueError("not a pdf")
            open("/tmp/t.pdf", "wb").write(b)
            open(out, "w").write(subprocess.run(["pdftotext", "-layout", "/tmp/t.pdf", "-"], capture_output=True, text=True).stdout); ok += 1
        except Exception as e: bad += 1; print("fail", code, t, u, e, flush=True)
print("fetched", ok, "failed", bad)
