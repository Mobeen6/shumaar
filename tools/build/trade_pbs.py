"""Trade by product from PBS's own HS 8-digit files, in US$ million by fiscal year.
Inputs (fetched by tools/docs_fetch.py):
  data_raw/pbs_trade/D-10_<Export|Import>-*  "(D-10) Exports/Imports by commodities and countries", June releases:
      cumulative July-June values for the year and the year before (PKR thousand), PDF or Excel
  data_raw/docs/pbs_trade_<exp|imp>_hs8_<YYYY-YYYY>.txt  annual "by commodities and countries" files (earlier years)
Rupees are converted at the fiscal-year average of SBP's monthly PKR/US$ rate (sbp.json, SBP EasyData).
Writes tools/data/trade_hs8_fy.csv (direction, hs8, commodity, fiscal_year, usd_m) and tools/data/trade_hs2_fy.csv."""
import glob, re, json, subprocess, os, openpyxl, pandas as pd
S = json.load(open("sbp.json"))["s"]["usd"]
def rate(fy):
    y = int(fy[:4]); ms = [f"{y}-{m:02d}" for m in range(7, 13)] + [f"{y+1}-{m:02d}" for m in range(1, 7)]
    v = [S[m] for m in ms if m in S]
    return sum(v) / len(v) if len(v) == 12 else None
num = lambda t: 0.0 if t in ("-", "--", "") else float(str(t).replace(",", ""))
# Each fiscal year is taken from ONE file: PBS files a year apart can use different HS editions, so mixing them counts
# the same goods twice under old and new codes. The file whose lines add up closest to its printed grand total wins.
rec = {}    # (dir, fy, file) -> {hs8: (pkr_thousand, name)}
grand = {}  # (dir, fy, file) -> printed grand total, PKR thousand
SRC = [None]
def put(d, hs, fy, v, name, pri=0): rec.setdefault((d, fy, SRC[0]), {}).setdefault(hs, (v, name))  # first line is the total; repeats follow page breaks
def put_grand(d, cur, prev, nums):
    nums = [n for n in nums if n]
    if len(nums) >= 4 and (d, cur, SRC[0]) not in grand: grand[(d, cur, SRC[0])] = nums[1]; grand[(d, prev, SRC[0])] = nums[3]
def gtot(line): return [num(t) for t in re.findall(r"\d[\d,]{6,}(?:\.\d+)?", line)]
def fy_of(y_end): return f"{y_end-1}-{str(y_end)[2:]}"

for f in sorted(glob.glob("data_raw/pbs_trade/D-10_*")):
    d = "export" if "Export" in f else "import"
    m = re.search(r"(\d{2})-?(\d{2,4})\.(pdf|xlsx)$", re.sub(r"-1\.xlsx$", ".xlsx", f))
    yy = re.search(r"(?:06-?|0?6)(20\d{2}|\d{2})(?:-1)?\.(?:pdf|xlsx)$", os.path.basename(f))
    if not yy: print("skip", f); continue
    ye = int(yy.group(1)); ye = ye + 2000 if ye < 100 else ye
    cur, prev = fy_of(ye), fy_of(ye - 1); SRC[0] = os.path.basename(f)
    if f.endswith(".xlsx"):
        ws = openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets[0]
        for r in ws.iter_rows(values_only=True):
            if any(isinstance(c, str) and c.strip().upper() == "GRAND TOTAL" for c in r): put_grand(d, cur, prev, [float(c) for c in r if isinstance(c, (int, float))])
            if isinstance(r[0], (int, float)) and r[0] > 10000:
                hs = f"{int(r[0]):08d}"; v = [num(c) if c is not None else 0.0 for c in r[3:11]]
                put(d, hs, cur, v[3], str(r[1]).strip(), 1); put(d, hs, prev, v[7], str(r[1]).strip(), 2)
    else:
        txt = subprocess.run(["pdftotext", "-layout", f, "-"], capture_output=True, text=True).stdout
        L = txt.splitlines(); TOK = r"(?<![\w.])(?:\d{1,3}(?:,\d{3})+|\d+|-)(?![\w.])"
        for li, line in enumerate(L):
            if "GRAND TOTAL" in line: put_grand(d, cur, prev, gtot(line))
            m = re.match(r"^\s*(\d{7,8})(\S.*|\s.*)$", line)
            if not m: continue
            toks = re.findall(TOK, m.group(2))
            if len(toks) < 8:  # some 2022 rows print their numbers on the next line
                nxt = next((x for x in L[li + 1:li + 4] if x.strip()), "")
                if re.match(r"^\s*(?:[A-Z][A-Z.]*\s+)?(?:[\d,]+|-)(?:\s+(?:[\d,]+|-))+\s*$", nxt): toks = toks + re.findall(TOK, nxt)
            if len(toks) < 8: continue
            v = [num(t) for t in toks[-8:]]
            name = re.split(r"\s{2,}", m.group(2).strip())[0]
            put(d, m.group(1).zfill(8), cur, v[3], name, 1); put(d, m.group(1).zfill(8), prev, v[7], name, 2)
    print(os.path.basename(f), d, cur, prev)

# earlier years: annual text files, "HSCODE COMMODITY UNIT qty value (year) qty value (previous year)"
for f in sorted(glob.glob("data_raw/docs/pbs_trade_*_hs8_*.txt")):
    d = "export" if "_exp_" in f else "import"; y0 = int(re.search(r"_(\d{4})-\d{4}\.txt$", f).group(1)); cur, prev = fy_of(y0 + 1), fy_of(y0); SRC[0] = os.path.basename(f)
    n = 0; TOK2 = r"(?<![\w.])(?:\d{1,3}(?:,\d{3})+|\d+|--?)(?![\w.])"
    for line in open(f, errors="ignore"):
        if re.search(r"G R A N D\s+T O T A L", line): put_grand(d, cur, prev, gtot(line))
        m = re.match(r"^\s*(\d{8})\s+(.*)$", line)
        if not m: continue
        toks = re.findall(TOK2, m.group(2))
        if len(toks) < 8: continue
        v = [num(t) for t in toks[-8:]]; name = re.split(r"\s{2,}", m.group(2).strip())[0]
        put(d, m.group(1), cur, v[3], name, 3); put(d, m.group(1), prev, v[7], name, 2); n += 1
    print(os.path.basename(f), d, cur, prev, n, "lines")

rows = []; pick = {}
for (d, fy, f), L in rec.items():
    tot = sum(v for v, _ in L.values()); g = grand.get((d, fy, f)); off = abs(tot / g - 1) if g else 1.0
    key = (round(off, 3), "txt" not in f and 0 or 1)
    if (d, fy) not in pick or key < pick[(d, fy)][0]: pick[(d, fy)] = (key, f, off)
for (d, fy), (_, f, off) in sorted(pick.items()):
    r = rate(fy); print(d, fy, f, f"lines sum to within {100*off:.2f}% of PBS's grand total")
    if r:
        for hs, (v, name) in rec[(d, fy, f)].items(): rows.append((d, hs, name, fy, v / 1000 / r))
t = pd.DataFrame(rows, columns=["direction", "hs8", "commodity", "fiscal_year", "usd_m"])
t.to_csv("tools/data/trade_hs8_fy.csv", index=False, float_format="%.4f")
h2 = t.assign(ch=t.hs8.str[:2]).groupby(["direction", "ch", "fiscal_year"], as_index=False).usd_m.sum()
h2.to_csv("tools/data/trade_hs2_fy.csv", index=False, float_format="%.1f")
print(t.groupby(["direction", "fiscal_year"]).usd_m.sum().round(0).unstack(0).to_string())
