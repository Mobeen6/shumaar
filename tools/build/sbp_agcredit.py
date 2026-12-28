"""SBP Agriculture Credit Data - District Wise, from SBP's own Excel release (data_raw/sbp_agcredit/, listed by
sbp.org.pk's agriculture-credit-data-district-wise page): farm-sector disbursement by district and holding class.
Writes tools/data/agcredit_district_fy.csv (fiscal_year, province, district, farm_disbursed_mn, farm_subsistence_mn,
farm_economic_mn, farm_above_economic_mn, farm_borrowers). Totals are summed from the holding classes."""
import glob, re, openpyxl, pandas as pd
FILES = {"2023-24": "data_raw/sbp_agcredit/district-wise-detail-july-june-2024.xlsx",
         "2021-22": "data_raw/sbp_agcredit/district-wise-detail-july-june-2022.xls",
         "2020-21": "data_raw/sbp_agcredit/DWS-Jul-Jun-2021.xls"}
PROV = {"PUNJAB": "Punjab", "SINDH": "Sindh", "KHYBER PAKHTUNKHWA": "Khyber Pakhtunkhwa", "KPK": "Khyber Pakhtunkhwa", "BALOCHISTAN": "Balochistan",
        "AZAD JAMMU & KASHMIR": "Azad Kashmir", "AJK": "Azad Kashmir", "AZAD KASHMIR": "Azad Kashmir", "GILGIT BALTISTAN": "Gilgit-Baltistan", "GILGIT-BALTISTAN": "Gilgit-Baltistan"}
def sheet_rows(path):
    if path.endswith(".xlsx"):
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
        for r in ws.iter_rows(values_only=True): yield list(r)
    else:
        import xlrd
        sh = xlrd.open_workbook(path).sheet_by_index(0)
        for i in range(sh.nrows): yield sh.row_values(i)
rows = []
for fy, path in FILES.items():
    try: it = list(sheet_rows(path))
    except Exception as e: print("skip", fy, e); continue
    prov, farm = None, True
    for r in it:
        r = [c for c in r if c not in (None, "")]
        if not r: continue
        s0 = str(r[0]).strip().upper()
        if "NON FARM" in " ".join(str(c).upper() for c in r if isinstance(c, str)): farm = False
        if not farm: continue
        p = next((PROV[k] for k in PROV if s0.startswith(k)), None)
        if p and (len(r) <= 2): prov = p; continue
        if prov and isinstance(r[0], str) and len(r) >= 17 and all(isinstance(x, (int, float)) for x in r[1:17]):
            if re.match(r"^(total|grand total|all\b)", s0, re.I): continue
            v = [float(x) for x in r[1:21]]
            rows.append({"fiscal_year": fy, "province": prov, "district": str(r[0]).strip(), "farm_subsistence_mn": v[1], "farm_economic_mn": v[6],
                         "farm_above_economic_mn": v[11], "farm_disbursed_mn": v[1] + v[6] + v[11], "farm_borrowers": v[0] + v[5] + v[10]})
d = pd.DataFrame(rows); d.to_csv("tools/data/agcredit_district_fy.csv", index=False)
print(d.groupby(["fiscal_year", "province"]).farm_disbursed_mn.sum().div(1000).round(1).unstack(0).to_string())
