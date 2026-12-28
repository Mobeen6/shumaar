"""National farm credit by size of holding, FY2009-10 onward, from SBP Annual Report statistical supplements
(table 2.8, Holding-wise Agricultural Credit Disbursement), data_raw/docs/sbp_ar_fy<yy>_stats_ch2.pdf and
sbp_ar_fy25_statistical_supplement.pdf. Writes tools/data/sbp_holding_credit.csv (Rs million, fiscal year)."""
import glob, re, subprocess, pandas as pd
rows = {}
num = lambda t: float(t.replace(",", ""))
def grab(txt):
    i = txt.find("Holding-wise Agricultural Credit Disbursement", txt.find("2.8 Holding"))
    seg = txt[i:i + 6000]
    out = {}
    for k, lab in [("subs", "Subsistence Holding"), ("econ", "Economic Holding"), ("above", "Above Economic Holding")]:
        m = re.search(r"^\s*" + lab + r"\s+((?:[\d,]+\.\d+\s+)+[\d,]+\.\d+)", seg, re.M)
        if m: out[k] = [num(x) for x in m.group(1).split()]
    return out
for f in sorted(glob.glob("data_raw/docs/sbp_ar_fy*_stats_ch2.pdf")):
    y = 2000 + int(re.search(r"fy(\d+)_", f).group(1))
    v = grab(subprocess.run(["pdftotext", "-layout", f, "-"], capture_output=True, text=True).stdout)
    if not v: print("no table", f); continue
    fys = [f"{y-4}-{str(y-3)[2:]}", f"{y-3}-{str(y-2)[2:]}", f"{y-2}-{str(y-1)[2:]}"]
    for k, vals in v.items():
        for fy, x in zip(fys, vals[:3]): rows.setdefault(fy, {})[k] = x
        rows.setdefault(f"{y-1}-{str(y)[2:]}", {})[k] = vals[-1]
f = "data_raw/docs/sbp_ar_fy25_statistical_supplement.pdf"
v = grab(subprocess.run(["pdftotext", "-layout", f, "-"], capture_output=True, text=True).stdout)
for k, vals in v.items():  # FY22, FY23, FY24 quarters (last = full year), FY25 quarters
    rows.setdefault("2021-22", {})[k] = vals[0]; rows.setdefault("2022-23", {})[k] = vals[1]
    if len(vals) >= 6: rows.setdefault("2023-24", {})[k] = vals[5]
    if len(vals) >= 10: rows.setdefault("2024-25", {})[k] = vals[9]
d = pd.DataFrame.from_dict(rows, orient="index").sort_index(); d.index.name = "fiscal_year"
d.to_csv("tools/data/sbp_holding_credit.csv"); print((d / 1000).round(1).to_string())
