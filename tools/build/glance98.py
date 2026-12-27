"""Read PBS's 1998 "District at a Glance" sheets (data_raw/census98/*.txt, pdftotext of the PDFs linked from
pbs.gov.pk/censusarchive/) into tools/data/census98_glance.csv, the input of census98.py."""
import glob, re, pandas as pd
n = lambda s: float(s.replace(",", "").strip())
rows = []
for f in sorted(glob.glob("data_raw/census98/*.txt")):
    t = open(f).read(); src = t.splitlines()[0][7:]
    m = re.search(r"([A-Z][A-Z .()\-]+?)\s+(DISTRICT|AGENCY)\s+AT\s+A\s+GLANCE", t)
    mc = re.search(r"CITY\s+DISTRICT\s+([A-Z]+)\s+AT\s+A\s+GLANCE", t)
    if mc: name = "CITY DISTRICT " + mc.group(1)
    elif m: name = re.sub(r"\s+", " ", m.group(1)).strip() + " " + m.group(2)
    else: print("not a district sheet:", f); continue
    r = {"district_1998": name, "src": src}
    def g(pat, k=1):
        x = re.search(pat, t, re.I | re.S); return n(x.group(k)) if x else None
    r["pop_1998"] = g(r"Population\s*-\s*1998\s+([\d,]+)")
    # first Male/Female after the 1998 population are counts; the ones after Literacy are rates
    tail = t[t.find("1998"):]
    mm = re.search(r"Male\s+([\d,]+)\s*\(", tail); ff = re.search(r"Female\s+([\d,]+)\s*\(", tail)
    r["male"] = n(mm.group(1)) if mm else None; r["female"] = n(ff.group(1)) if ff else None
    r["sex_ratio"] = g(r"Sex\s+Ratio\s*\(\s*males\s+per\s+100\s+females\s*\)\s*([\d.]+)")
    r["urban"] = g(r"Urban\s+Population\s+([\d,]+)")
    r["avg_hh_size"] = g(r"Average\s+Household\s+Size\s+([\d.]+)")
    lit = re.search(r"Literacy\s+Ratio\s*\(10\s*\+\)\s*([\d.]+)\s*%?.*?Male\s+([\d.]+)\s*%.*?Female\s+([\d.]+)\s*%", t, re.I | re.S)
    if lit: r["lit"], r["litm"], r["litf"] = n(lit.group(1)), n(lit.group(2)), n(lit.group(3))
    r["housing_units"] = g(r"Total\s+Housing\s+Units\s+([\d,]+)")
    r["pacca_pct"] = g(r"Pacca\s+Housing\s+Units\s+[\d,]+\s*\(\s*([\d.]+)")
    r["elec_pct"] = g(r"having\s+Electricity\s+[\d,]+\s*\(\s*([\d.]+)")
    r["piped_pct"] = g(r"having\s+Piped\s+Water\s+[\d,]+\s*\(\s*([\d.]+)")
    r["gas_pct"] = g(r"Gas\s+for\s+Cooking\s+[\d,]+\s*\(\s*([\d.]+)")
    rows.append(r)
d = pd.DataFrame(rows).drop_duplicates("district_1998")
d["urban_pct"] = 100 * d.urban / d.pop_1998
d.loc[~d.avg_hh_size.between(3, 12), "avg_hh_size"] = None  # Ghotki's sheet prints 505
bad = d[d[["pop_1998", "lit", "litf", "avg_hh_size"]].isna().any(axis=1)]
if len(bad): print("incomplete:", bad[["district_1998", "src"]].to_dict("records"))
# PBS's own sheets carry a few slips (e.g. Lakki Marwat's male count, Mansehra's female count); census98.py uses
# population, sex ratio, literacy and household size, which are printed separately
# checks: male + female = population; literacy between the sexes
chk = d[(abs(d.male + d.female - d.pop_1998) > 0.002 * d.pop_1998) | (d.lit < d.litf) | (d.lit > d.litm)]
if len(chk): print("check:", chk[["district_1998", "pop_1998", "male", "female", "lit", "litm", "litf"]].to_string())
d.drop(columns=["src"]).to_csv("tools/data/census98_glance.csv", index=False)
d[["district_1998", "src"]].to_csv("tools/data/census98_glance_sources.csv", index=False)
print(len(d), "district sheets")
