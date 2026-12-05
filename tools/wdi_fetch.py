"""Fetch World Bank WDI series for Pakistan and comparators, 1960 onwards -> wdi.json.
Child and maternal mortality for the region; economy series (growth, inflation, current account,
reserves, savings, investment, exports) for Pakistan, Bangladesh, India and Vietnam.
Runs on GitHub Actions, where api.worldbank.org is reachable."""
import json, urllib.request, time, datetime

IND = {
    "SH.DYN.MORT": "Under-5 mortality, per 1,000 live births",
    "SP.DYN.IMRT.IN": "Infant mortality, per 1,000 live births",
    "SH.DYN.NMRT": "Neonatal mortality, per 1,000 live births",
    "SH.DYN.MORT.MA": "Under-5 mortality, boys, per 1,000 live births",
    "SH.DYN.MORT.FE": "Under-5 mortality, girls, per 1,000 live births",
    "SH.STA.MMRT": "Maternal mortality, per 100,000 live births",
    "SH.DTH.MORT": "Under-5 deaths, number",
    "SH.DTH.NMRT": "Neonatal deaths, number",
}
CTY = "PAK;IND;BGD;NPL;LKA;AFG;IRN;IDN;EGY;NGA;WLD;SAS;LMC"
ECON = {
    "NY.GDP.MKTP.KD.ZG": "GDP growth, annual %",
    "FP.CPI.TOTL.ZG": "Inflation, consumer prices, annual %",
    "BN.CAB.XOKA.GD.ZS": "Current account balance, % of GDP",
    "FI.RES.TOTL.CD": "Total reserves including gold, current US$",
    "FI.RES.TOTL.MO": "Total reserves in months of imports",
    "NY.GNS.ICTR.ZS": "Gross national savings, % of GDP",
    "NE.GDI.TOTL.ZS": "Gross capital formation, % of GDP",
    "NE.EXP.GNFS.ZS": "Exports of goods and services, % of GDP",
}
CTY_ECON = "PAK;BGD;IND;VNM"

out = {"fetched": datetime.date.today().isoformat(),
       "source": "World Bank WDI (UN IGME for child mortality; UN MMEIG for maternal mortality)", "ind": {}}
JOBS = [(c, n, CTY) for c, n in IND.items()] + [(c, n, CTY_ECON) for c, n in ECON.items()]
for code, name, cty in JOBS:
    url = f"https://api.worldbank.org/v2/country/{cty}/indicator/{code}?format=json&per_page=20000&date=1960:2030"
    data = None
    for attempt in range(4):
        try:
            data = json.load(urllib.request.urlopen(url, timeout=60))
            break
        except Exception as e:
            print("retry", code, e)
            time.sleep(5)
    if not data or len(data) < 2:
        continue
    series = {}
    for r in data[1] or []:
        if r["value"] is not None:
            series.setdefault(r["countryiso3code"] or r["country"]["id"], []).append([int(r["date"]), (round(r["value"]) if abs(r["value"]) > 1e6 else round(r["value"], 1))])
    out["ind"][code] = {"name": name, "lastupdated": data[0].get("lastupdated"),
                        "data": {k: sorted(v) for k, v in series.items()}}
    print(code, len(series), "countries; Pakistan latest", sorted(series.get("PAK", []))[-1:])

json.dump(out, open("wdi.json", "w"), separators=(",", ":"))
