"""Are poor districts catching up? Census 1998, 2017 and 2023 on the 1998 district map -> tools/data/catchup.json
Districts created after 1998 are added back to the district they were cut from, using head counts (literate people / people 10+).
Agencies of former FATA have no 1998 district sheet and are left out. Frontier Regions merged into six KP districts by 2023 are flagged (fr)."""
import json, re, numpy as np, pandas as pd
rng = np.random.default_rng(11)
nz = lambda s: re.sub(r"[^A-Z]", "", re.sub(r"\b(CITY DISTRICT|DISTRICT|AGENCY|CITY)\b", "", s.upper()))
FIX = {"DERAISMIALKHAN": "DERAISMAILKHAN", "JACCOBABAD": "JACOBABAD", "SHAIWAL": "SAHIWAL", "SHIKAPUR": "SHIKARPUR", "MALAKANDPROTECTEDAREA": "MALAKAND", "NAWABSHAH": "SHAHEEDBENAZIRABAD", "BOLAN": "KACHHI", "LAYYAH": "LAYYAH"}
PAR = {}
for p, k in {"KARACHI": "KARACHICENTRAL KARACHIEAST KARACHISOUTH KARACHIWEST KORANGI MALIR KEAMARI KORANGIKARACHI MALIRKARACHI CENTRALKARACHI EASTKARACHI SOUTHKARACHI WESTKARACHI", "SHEIKHUPURA": "NANKANASAHIB", "JHANG": "CHINIOT", "JACOBABAD": "KASHMORE KASHMOR",
    "LARKANA": "KAMBARSHAHDADKOT QAMBARSHAHDADKOT KAMBARSHAHDAD KAMBERSHAHDADKOT", "DADU": "JAMSHORO", "HYDERABAD": "MATIARI TANDOALLAHYAR TANDOMUHAMMADKHAN", "THATTA": "SUJAWAL", "ZHOB": "SHERANI SHEERANI", "CHAGAI": "NUSHKI", "KHARAN": "WASHUK", "JAFFARABAD": "SOHBATPUR USTAMUHAMMAD",
    "KALAT": "SURAB SHAHEEDSIKANDARABAD", "LORALAI": "DUKI", "KILLAABDULLAH": "CHAMAN", "SIBI": "HARNAI LEHRI", "KOHISTAN": "LOWERKOHISTAN UPPERKOHISTAN KOLAIPALAS KOLAIPALASKOHISTAN KOHISTANLOWER KOHISTANUPPER KOLAIPALLAS KOLAIPALLASKOHISTAN", "MANSEHRA": "TORGHAR", "CHITRAL": "LOWERCHITRAL UPPERCHITRAL CHITRALLOWER CHITRALUPPER",
    "MALAKAND": "MALAKANDPROTECTEDAREA", "KACHHI": "BOLAN KACHHIBOLAN", "SHAHEEDBENAZIRABAD": "NAWABSHAH BENAZIRABAD", "LAYYAH": "LEIAH", "MIRPURKHAS": "", "LASBELA": "HUB", "NAUSHAHROFEROZE": "NAUSHAHROFEROZ", "MUSAKHEL": "MUSAKHAIL", "KECH": "KECHTURBAT TURBAT", "BATAGRAM": "BATTAGRAM", "UMERKOT": "UMARKOT"}.items():
    for c in k.split(): PAR[c] = p
a = pd.read_csv("tools/data/census98_glance.csv"); a["k"] = [FIX.get(nz(x), nz(x)) for x in a.district_1998]; a = a.set_index("k")
b = pd.read_csv("tools/data/census17_districts.csv"); b["k"] = [PAR.get(nz(x), nz(x)) for x in b.district_2017]
c = pd.read_csv("tools/data/census23_districts.csv.gz"); c["k"] = [PAR.get(nz(x), nz(x)) for x in c.district]

g = b[~b.k.str.startswith("FR")].groupby("k")[["pop_2017", "lit_all", "pop10_all", "lit_f", "pop10_f", "lit_m", "pop10_m"]].sum()
b["k2"] = b.k.replace({"FRBANNU": "BANNU", "FRDIKHAN": "DERAISMAILKHAN", "FRKOHAT": "KOHAT", "FRLAKKIMARWAT": "LAKKIMARWAT", "FRPESHAWAR": "PESHAWAR", "FRTANK": "TANK"}); g2 = b.groupby("k2")[["lit_f", "pop10_f", "lit_all", "pop10_all"]].sum()
X = a.join(g, how="inner").copy(); X["prov"] = c.groupby("k").province.first()
X["w98"], X["w17"] = X.pop_1998, X.pop_2017
X["f98"], X["f17"], X["f17b"] = X.litf, 100 * X.lit_f / X.pop10_f, (100 * g2.lit_f / g2.pop10_f).reindex(X.index)
X["t98"], X["t17"], X["t17b"] = X.lit, 100 * X.lit_all / X.pop10_all, (100 * g2.lit_all / g2.pop10_all).reindex(X.index); X["m98"], X["m17"] = X.litm, 100 * X.lit_m / X.pop10_m
def m23(col, w): c["_"] = c[col] * c[w]; q = c.groupby("k")[["_", w]].sum(); return (q["_"] / q[w]).reindex(X.index)
X["f23"], X["t23"], X["m23"] = m23("literacy_rate_female_pct", "female"), m23("literacy_rate_pct", "population_2023"), m23("literacy_rate_male_pct", "male"); X["w23"] = c.groupby("k").population_2023.sum()
X["e98"] = X.elec_pct; X["e23"] = m23("hh_electricity_pct", "households")
h = pd.read_csv("tools/data/census17_housing.csv")
wm = lambda s, w: float((s * w).sum() / w.sum())
def quarters(x, w, k=4):
    o = x.sort_values().index; cw = w[o].cumsum() / w[o].sum(); return pd.Series(np.minimum((cw.values * k - 1e-9).astype(int), k - 1), index=o).reindex(x.index)
SH = {"Khyber Pakhtunkhwa": "KP", "Islamabad Capital Territory": "Islamabad"}; X["p"] = X.prov.replace(SH)
out = {"n": len(X), "q": {}, "gap_resorted": {}, "sd": {}}
W = ["w98", "w17", "w23"]
for nm, cols in {"women": ["f98", "f17", "f23"], "men": ["m98", "m17", "m23"], "all": ["t98", "t17", "t23"]}.items():
    q = quarters(X[cols[0]], X.w98); out["q"][nm] = [[round(wm(X[y][q == j], X[w][q == j]), 1) for y, w in zip(cols, W)] for j in range(4)]
    r = []
    for y, w in zip(cols, W): z = quarters(X[y], X[w]); r.append(round(wm(X[y][z == 3], X[w][z == 3]) - wm(X[y][z == 0], X[w][z == 0]), 1))
    out["gap_resorted"][nm] = r; out["sd"][nm] = [round(float(np.sqrt(wm((X[y] - wm(X[y], X[w])) ** 2, X[w]))), 1) for y, w in zip(cols, W)]
E_ = X.dropna(subset=["e98"]); q = quarters(E_.e98, E_.w98); out["q"]["elec"] = [[round(wm(E_[y][q == j], E_[w][q == j]), 1) for y, w in (("e98", "w98"), ("e23", "w23"))] for j in range(4)]
qf = quarters(X.f98, X.w98); out["bottom"] = sorted(X.index[qf == 0]); out["bottom_n"] = int((qf == 0).sum()); top98 = wm(X.f98[qf == 3], X.w98[qf == 3])
out["below98top"] = [round(top98, 1), int((X.f23 < top98).sum()), round(float(X.w23[X.f23 < top98].sum() / 1e6), 1), round(float(100 * X.w23[X.f23 < top98].sum() / X.w23.sum()))]
out["prov"] = {p: [round(wm(Y[y], Y[w]), 1) for y, w in (("f98", "w98"), ("f17", "w17"), ("f23", "w23"))] for p, Y in X.groupby("p")}
out["prov"]["Pakistan"] = [round(wm(X[y], X[w]), 1) for y, w in (("f98", "w98"), ("f17", "w17"), ("f23", "w23"))]
Y = X[(X.p == "Sindh") & (X.index != "KARACHI")]; out["prov"]["Sindh outside Karachi"] = [round(wm(Y[y], Y[w]), 1) for y, w in (("f98", "w98"), ("f17", "w17"), ("f23", "w23"))]
Z = X[X.p != "Islamabad"]; P = pd.get_dummies(Z.p).astype(float).drop(columns="Punjab")
def ols(y, *v):
    M = np.column_stack([np.ones(len(Z)), *v]).astype(float); B = np.linalg.inv(M.T @ M); be = B @ M.T @ y; e = y - M @ be; hh = np.einsum("ij,jk,ik->i", M, B, M)
    return be, np.sqrt(np.diag(B @ (M.T * (e / (1 - hh)) ** 2) @ M @ B)), 1 - e @ e / ((y - y.mean()) @ (y - y.mean()))
be, se, r2 = ols((Z.f23 - Z.f98).to_numpy(float), Z.f98, Z.f98 ** 2, P); out["prov_gap"] = {c_: [round(be[3 + i], 1), round(se[3 + i], 1)] for i, c_ in enumerate(P.columns)}; out["prov_gap_r2"] = round(r2, 2)
for t, a_, b_ in (("98_17", "f98", "f17"), ("17_23", "f17b", "f23"), ("98_23", "f98", "f23")):
    for l, v in (("raw", [Z[a_]]), ("within", [Z[a_], P])): be, se, _ = ols((Z[b_] - Z[a_]).to_numpy(float), *v); out[f"beta_{t}_{l}"] = [round(be[1], 3), round(se[1], 3)]
for t, y, w in zip(("98", "17", "23"), ("f98", "f17", "f23"), W):
    mu = wm(X[y], X[w]); pm = X.p.map({p: wm(Q[y], Q[w]) for p, Q in X.groupby("p")}); out["between_" + t] = round(100 * wm((pm - mu) ** 2, X[w]) / wm((X[y] - mu) ** 2, X[w]))
G = json.load(open("districts.geojson")); D = json.load(open("districts.json")); FX = {"CENTRALKARACHI": "KARACHI", "DIKHAN": "DERAISMAILKHAN", "LEIAH": "LAYYAH"}
poly = {}
for i, f in enumerate(G["features"]):
    if f["properties"]["p"] in ("Gilgit-Baltistan", "Azad Jammu & Kashmir"): continue
    k = nz(f["properties"]["n"]); k = FX.get(k, PAR.get(k, k))
    if k in X.index: poly.setdefault(k, []).append(i)
    else: print("no 1998 parent:", f["properties"]["n"])
print("parents without polygon", sorted(set(X.index) - set(poly)))
NM = {"KARACHI": "Karachi", "SHAHEEDBENAZIRABAD": "Shaheed Benazir Abad (Nawabshah)"}
kids = pd.concat([b[["k", "district_2017"]].rename(columns={"district_2017": "d"}), c[["k", "district"]].rename(columns={"district": "d"})])
def name(k): return NM.get(k) or next((G["features"][i]["properties"]["n"] for i in poly[k] if PAR.get(nz(G["features"][i]["properties"]["n"]), "") != k or k in ("LAYYAH",)), k.title())
fr = {"BANNU", "DERAISMAILKHAN", "KOHAT", "LAKKIMARWAT", "PESHAWAR", "TANK"}
out["pts"] = [[name(k), r.p, round(r.f98, 1), round(r.f17, 1), round(r.f23, 1), round(r.w23 / 1e6, 2), int(len(poly[k]) > 1), int(k in fr), round(r.t98, 1), round(r.t17, 1), round(r.t23, 1)] for k, r in X.sort_values("f98").iterrows()]
D["inds"]["cu_litf"] = {"label": "Women's literacy, points gained 1998-2023", "src": "Census 1998 and 2023", "theme": "Education", "hb": False, "unit": "points", "rural": False, "noN": True, "tier": "official", "orig": "PBS censuses of 1998 and 2023, women aged 10+, on 1998 district borders: districts created later carry the figure of the district they were cut from.", "check": "PBS census counts; computed on 1998 borders."}
[v.pop("cu_litf", None) for v in D["vals"].values()]; D["prov"]["cu_litf"] = {({"KP": "Khyber Pakhtunkhwa"}.get(p, p)): round(v[2] - v[0], 1) for p, v in out["prov"].items() if p in ("Pakistan", "Punjab", "Sindh", "KP", "Balochistan")}
for k, L in poly.items():
    for i in L: D["vals"][str(i)]["cu_litf"] = [round(float(X.f23[k] - X.f98[k]), 1), 99999]
json.dump(out, open("tools/data/catchup.json", "w"), indent=0, default=float); json.dump(D, open("districts.json", "w"), separators=(",", ":"), ensure_ascii=False)
for k, v in out.items(): print(k, v if k != "pts" else [p[:5] for p in v][:200])
x = X[(X.f98.between(18, 30))]; print(x.sort_values("f98")[["p", "f98", "f23"]].round(1).to_string()); u = X.sort_values("f98"); print("unweighted quarter gaps", [round(u[y].iloc[-25:].mean() - u[y].iloc[:25].mean(), 1) for y in ("f98", "f17", "f23")])
