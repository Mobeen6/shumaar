"""Table 145, Agricultural Statistics of Pakistan 2024-25 (monthly wholesale wheat, Rs/40 kg) -> tools/data/wheat_wholesale.json.
The 2024-25 rows are about 2.5 times the level of every other source: they are per 100 kg, so they are multiplied by 0.4."""
import re, json, subprocess, sys
t = subprocess.run(["pdftotext", "-layout", "data_raw/docs/mnfsr_asp_2024-25.pdf", "-"], capture_output=True, text=True).stdout
i = [m.start() for m in re.finditer("Monthly Wholesale Price of Wheat", t)]
seg = t[i[1]:i[1] + 16000]; out = {}; mk = None
for l in seg.splitlines():
    m = re.match(r"\s*(Lahore|Rawalpindi|Multan|Hyderabad|Sukkur|Peshawar|Quetta)\s*$", l)
    if m: mk = m.group(1); continue
    m = re.match(r"\s*(20\d\d-\d\d)\s+(.*)", l)
    if m and mk:
        v = m.group(2).split()
        if len(v) != 13 or m.group(1) in out.get(mk, {}): continue
        k = .4 if m.group(1) == "2024-25" else 1
        out.setdefault(mk, {})[m.group(1)] = [None if x == "-" else round(float(x) * k) for x in v[:12]]
json.dump(out, open("tools/data/wheat_wholesale.json", "w"))
for k, v in out.items(): print(k, len(v), v["2023-24"], v["2024-25"])
