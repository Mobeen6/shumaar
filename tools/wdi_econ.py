"""Rebuild trade.json's 'econ' block (the Economy and Trade charts) from wdi.json, 1960 onwards.
Keeps the existing block if the World Bank fetch did not return the series."""
import json
W = json.load(open('wdi.json'))['ind']
T = json.load(open('trade.json'))
need = ["NY.GDP.MKTP.KD.ZG", "FP.CPI.TOTL.ZG", "BN.CAB.XOKA.GD.ZS", "FI.RES.TOTL.CD", "FI.RES.TOTL.MO",
        "NY.GNS.ICTR.ZS", "NE.GDI.TOTL.ZS", "NE.EXP.GNFS.ZS"]
if not all(c in W and W[c]['data'].get('PAK') for c in need):
    print('econ series missing from wdi.json; trade.json left as is'); raise SystemExit
def ser(code, cty='PAK', scale=1, nd=1):
    return {y: (round(v / scale, nd) if v is not None else None) for y, v in W[code]['data'].get(cty, [])}
last = max(y for y, _ in W["NY.GDP.MKTP.KD.ZG"]['data']['PAK'])
years = list(range(1960, last + 1))
col = lambda d: [d.get(y) for y in years]
E = {"years": years,
     "growth": col(ser("NY.GDP.MKTP.KD.ZG")), "cpi": col(ser("FP.CPI.TOTL.ZG")), "ca": col(ser("BN.CAB.XOKA.GD.ZS")),
     "res": col(ser("FI.RES.TOTL.CD", scale=1e9)), "resmo": col(ser("FI.RES.TOTL.MO")),
     "invser": col(ser("NE.GDI.TOTL.ZS")),
     "savser": {c: col(ser("NY.GNS.ICTR.ZS", c)) for c in ["PAK", "BGD", "IND"]},
     "expser": {c: col(ser("NE.EXP.GNFS.ZS", c)) for c in ["PAK", "BGD", "IND", "VNM"]}}
T['econ'] = E
json.dump(T, open('trade.json', 'w'), separators=(',', ':'))
first = {k: next((years[i] for i, v in enumerate(E[k] if isinstance(E[k], list) else E[k]['PAK']) if v is not None), None) for k in E if k != 'years'}
print('econ rebuilt', years[0], '-', years[-1], 'first Pakistan year per series:', first)
