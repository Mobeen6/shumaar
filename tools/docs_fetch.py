"""Fetch official reference documents (annual) into data_raw/docs/: NEPRA State of Industry and DISCO performance
reports, Finance Division Budget in Brief, MNFSR Agricultural Statistics of Pakistan.
Files are streamed to disk; very large PDFs are kept only as text (pdftotext, low memory)."""
import os, sys, urllib.request, urllib.parse, subprocess, gzip, shutil
HDR={'Accept':'application/pdf,text/html,*/*','User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36','Accept-Language':'en-US,en;q=0.9','Referer':'https://beoe.gov.pk/reports-and-statistics'}
D='data_raw/docs'; os.makedirs(D,exist_ok=True)
def log(m): print(m,flush=True); open(f'{D}/log.txt','a').write(m+'\n')
def fetch(u,dest):
    u=urllib.parse.quote(u,safe=':/?=&%')
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=HDR),timeout=120) as r, open(dest,'wb') as f: shutil.copyfileobj(r,f,1<<20)
        with open(dest,'rb') as f: h=f.read(4); ok=h==b'%PDF' or (dest.endswith('.txt') and h[:1] not in (b'<',)) or (dest.endswith('.xlsx') and h[:2]==b'PK') or (dest.endswith('.xls') and h[:4]==b'\xd0\xcf\x11\xe0') or (dest.endswith('.html') and h[:1] in (b'<',b'\n',b' '))
        if not ok: os.remove(dest)
        return ok
    except Exception as e:
        log(f'fail {u} {e}'); 
        if os.path.exists(dest): os.remove(dest)
        return False
U={'nepra_sir_2025.pdf':['https://www.nepra.org.pk/publications/State of Industry Reports/State of Industry Report 2025.pdf'],
   **{f'nepra_sir_{y}.pdf':[f'https://www.nepra.org.pk/publications/State of Industry Reports/State of Industry Report {y}.pdf'] for y in range(2018,2025)},
   'nepra_per_disco_2024-25.pdf':['https://nepra.org.pk/M&E/PER/Distribution/2026/PER 2024-25 Distribution Companies.pdf'],
   'budget_in_brief_2025-26.pdf':['https://finance.gov.pk/budget/budget_2025_26/budget_in_brief_10062025.pdf'],
   'budget_in_brief_2026-27.pdf':['https://finance.gov.pk/budget/budget_2026_27/budget_in_brief.pdf','https://finance.gov.pk/budget/budget_2026_27/Budget_in_Brief_2026_27.pdf','https://finance.gov.pk/budget/budget_2026_27/budget_in_brief_2026_27.pdf'],
   'budget_in_brief_2024-25.pdf':['https://www.finance.gov.pk/budget/Budget_2024_25/Budget_in_Brief.pdf'],
   'budget_in_brief_2023-24.pdf':['https://www.finance.gov.pk/budget/Budget_2023_24/Budget_in_Brief.pdf'],
   'budget_in_brief_2022-23.pdf':['https://www.finance.gov.pk/budget/Budget_2022_23/Budget_in_Brief_English.pdf'],
   'mnfsr_asp_2024-25.pdf':['https://mnfsr.gov.pk/SiteImage/Publication/ASP 2024-25 FINAL.pdf']}
# PBS Census 2023 Table 26: structures by type, by district
U['census23_table_26_kp_districts.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/table_26_kp_districts.xlsx','https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_26_kp_districts.xlsx']
U['census23_table_26_punjab_districts.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/table_26_punjab_districts.xlsx','https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_26_punjab_districts.xlsx']
U['census23_table_26_sindh_districts.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/table_26_sindh_districts.xlsx','https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_26_sindh_districts.xlsx']
U['census23_table_26_balochistan_districts.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/table_26_balochistan_districts.xlsx','https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_26_balochistan_districts.xlsx']
U['census23_table_26_balochistan_district.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/table_26_balochistan_district.xlsx','https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_26_balochistan_district.xlsx']
U['census23_table_26_islamabad.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/table_26_islamabad.xlsx','https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_26_islamabad.xlsx']
# MNFSR Crops Area and Production by districts (all provinces)
U['mnfsr_cap_2024-25.pdf']=['https://mnfsr.gov.pk/SiteImage/Publication/CAP 2024-25.pdf']
U['mnfsr_cap_2023-24.pdf']=['https://mnfsr.gov.pk/SiteImage/Downloads/Cap_2024 updated Final.pdf']
U['mnfsr_cap_2022-23.pdf']=['https://mnfsr.gov.pk/SiteImage/Downloads/Crops Area AND Production by 2022-23.pdf']
# Punjab Crop Reporting Service final estimates, district-wise (crs-agripunjab does not resolve from runners)
for y in ['2024-25','2025-26']:
    U[f'crs_punjab_final_rabi_{y}.pdf']=[f'https://agripunjab.punjab.gov.pk/system/files/Final Rabi Estimates {y}.pdf']
for y in ['2023-24','2024-25']:
    U[f'crs_punjab_final_kharif_{y}.pdf']=[f'https://agripunjab.punjab.gov.pk/system/files/Final Kharif Estimates {y}.pdf']
# PBS PSLM 2019-20 district report (for validating inherited district layers)
U['pslm_2019_20_district.pdf']=['https://www.pbs.gov.pk/sites/default/files/pslm/publications/PSLM_2019_20_District_Level.pdf','https://www.pbs.gov.pk/sites/default/files/pslm/publications/pslm_district_2019-20/PSLM_2019_20_District_Level.pdf']
U['pslm_2019_20_district_keyfindings.pdf']=['https://www.pbs.gov.pk/sites/default/files/pslm/publications/pslm_district_2019-20/Key_Finding_Report_of_PSLM_District_Level_Survey_2019-20.pdf','https://www.pbs.gov.pk/wp-content/uploads/2020/07/Key_Finding_Report_of_PSLM_District_Level_Survey_2019-20.pdf']
# PBS PSLM district tables 2.14a: literacy 10+ by sex, urban/rural (for district gender gaps over time)
U['pslm_2019_20_table_2_14a.pdf']=['https://www.pbs.gov.pk/sites/default/files//pslm/publications/pslm_district_2019-20/tables/2.14a.pdf','https://www.pbs.gov.pk/sites/default/files/pslm/publications/pslm_district_2019-20/tables/2.14a.pdf']
U['pslm_2012_13_table_2_14a.pdf']=['https://www.pbs.gov.pk/sites/default/files/pslm/publications/pslm_prov_dist_2012-13/education/2.14a.pdf']
U['pslm_2004_05_table_2_14a.pdf']=['https://www.pbs.gov.pk/sites/default/files/pslm/publications/pslm0405_district/table2.14a.pdf']
U['pslm_2014_15_table_2_14a.pdf']=['https://www.pbs.gov.pk/sites/default/files/pslm/publications/pslm_prov_dist_2014-15/education/2.14a.pdf','https://www.pbs.gov.pk/sites/default/files/pslm/publications/pslm_prov_dist_2014-15/tables/2.14a.pdf']
# Constituency view: 2024 general election constituency table (NA no., district, winner)
U['wiki_2024_pak_election.html']=['https://en.wikipedia.org/wiki/2024_Pakistani_general_election']
# IMF tracker: EFF third review staff report (May 2026), Table 1 QPCs/ITs
U['imf_cr_26_101_third_review.pdf']=['https://www.imf.org/-/media/files/publications/cr/2026/english/1pakea2026001.pdf','https://www.finance.gov.pk/mefp/imf_country_report_may2026.pdf']
# Justice: LJCP Judicial Statistics of Pakistan (annual) and bi-annual reports; PBS social statistics index (crime tables)
# unreachable from GitHub runners: U['ljcp_js_2024.pdf']=['https://ljcp.gov.pk/SiteImage/Misc/files/6880(25)Judicial Statistics 2024.pdf']
# unreachable from GitHub runners: U['ljcp_js_2023.pdf']=['https://ljcp.gov.pk/SiteImage/Misc/files/F1669(24)Judicial Statistics 2023.pdf']
# unreachable from GitHub runners: U['ljcp_biannual_2024h1.pdf']=['https://ljcp.gov.pk/SiteImage/Misc/files/3bar (2).pdf']
# unreachable from GitHub runners: U['ljcp_biannual_2023h2.pdf']=['https://ljcp.gov.pk/SiteImage/Misc/files/bar.pdf']
U['pbs_crime_by_province.pdf']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/Crime-by-Type-by-Provinces.pdf']
U['pbs_crime_by_province.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/Crime-by-Type-by-Provinces.xlsx']
U['pbs_crime_district_balochistan.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/Baloch.xlsx']
U['pbs_crime_district_punjab.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/Punjab.xlsx', 'https://www.pbs.gov.pk/wp-content/uploads/2020/07/Punjab-1.xlsx']
U['pbs_crime_district_sindh.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/Sindh.xlsx', 'https://www.pbs.gov.pk/wp-content/uploads/2020/07/Sindh-1.xlsx']
U['pbs_crime_district_kp.xlsx']=['https://www.pbs.gov.pk/wp-content/uploads/2020/07/KP.xlsx', 'https://www.pbs.gov.pk/wp-content/uploads/2020/07/KPK.xlsx', 'https://www.pbs.gov.pk/wp-content/uploads/2020/07/Khyber-Pakhtunkhwa.xlsx']

# PBS Census 2023 district tables (district and tehsil rows) for the tehsil map: tables 1, 5, 12, 20-24
for n in [1, 5, 12, 20, 21, 22, 23, 24, 25]:
    for pv in ["punjab", "kp", "sindh", "balochistan"]:
        for ext in ["xlsx", "pdf"]:
            U[f"census23_table_{n}_{pv}_districts.{ext}"] = [f"https://www.pbs.gov.pk/wp-content/uploads/2020/07/table_{n}_{pv}_districts.{ext}",
                f"https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_{n}_{pv}_districts.{ext}",
                f"https://www.pbs.gov.pk/wp-content/uploads/census_tables/tables/table_{n}_{pv}_districts.{ext}"]
    for ext in ["xlsx", "pdf"]:
        U[f"census23_table_{n}_islamabad.{ext}"] = [f"https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_{n}_islamabad.{ext}",
            f"https://www.pbs.gov.pk/wp-content/uploads/census_tables/tables/table_{n}_islamabad.{ext}"]
U["census23_table_21_punjab_districts.pdf"].append("https://www.pbs.gov.pk/sites/default/files/population/2023/tables/table_21_pnujab_districts.pdf")

# SBP Agriculture Credit Data - District Wise, full fiscal-year (July-June) releases
for y in range(2018, 2027):
    for ext in ["xlsx", "xls", "pdf"]:
        U[f"sbp_agcredit_jul_jun_{y}.{ext}"] = [f"https://www.sbp.org.pk/acd/DWS-Jul-Jun-{y}.{ext}", f"https://www.sbp.org.pk/acd/DWD-Jul-Jun-{y}.{ext}",
            f"https://www.sbp.org.pk/acd/DWD-Jun-{y}.{ext}", f"https://www.sbp.org.pk/acd/DWS-Jun-{y}.{ext}", f"https://www.sbp.org.pk/acd/DWD-June-{y}.{ext}",
            f"https://www.sbp.org.pk/acd/DWS-Jul-June-{y}.{ext}", f"https://www.sbp.org.pk/acd/{y}/DWS-Jul-Jun-{y}.{ext}"]

# PBS annual "Exports/Imports by commodities and countries" (HS 8-digit, rupees), FY2015-16 to FY2020-21
B7 = "https://www.pbs.gov.pk/wp-content/uploads/2020/07/"
for fl, FL in [("exp", "EXPORTS"), ("imp", "IMPORTS")]:
    for y in range(2015, 2022):
        yy = f"{y}-{y+1}"; ys = f"{y}-{str(y+1)[2:]}"
        names = [f"{FL}-BY-COMMODITIES-AND-COUNTRIES-{yy}-1", f"{FL}-BY-COMMODITIES-AND-COUNTRIES-{yy}", f"{FL}-BY-COMMODITIES-AND-COUNTRIES-{ys}",
                 f"{FL}-BY-COMMODITIES-AND-COUNTRIES-{ys}-1", f"{FL.title()}-by-commodities-and-countries-{yy}", f"{FL.title()}-by-commodities-and-countries-{ys}"]
        for ext in ["txt", "pdf", "xlsx"]:
            U[f"pbs_trade_{fl}_hs8_{yy}.{ext}"] = [B7 + n + "." + ext for n in names]

# SBP Annual Report statistical supplement: holding-wise agricultural credit (table 2.8), province-wise (2.7)
U["sbp_ar_fy25_statistical_supplement.pdf"] = ["https://www.sbp.org.pk/assets/document/publications/reports/annual/aarFY25/Statistical-Supplement/Complete-Statistical-Supplement.pdf"]
U["sbp_ar_fy20_statistical_supplement.pdf"] = ["https://www.sbp.org.pk/reports/annual/arFY20/Statistical-Supplement/Complete-Statistical-Supplement.pdf", "https://www.sbp.org.pk/reports/annual/arFY20/Statistical-Supplement/Complete.pdf"]
U["sbp_ar_fy15_statistical_supplement.pdf"] = ["https://www.sbp.org.pk/reports/annual/arFY15/Statistical-Supplement/Complete-Statistical-Supplement.pdf", "https://www.sbp.org.pk/reports/annual/arFY15/Stats/Complete.pdf"]

# SBP Annual Report statistical supplements, chapter 2 (table 2.8 holding-wise agricultural credit), FY10-FY24
for y in range(10, 25):
    U[f"sbp_ar_fy{y}_stats_ch2.pdf"] = [f"https://www.sbp.org.pk/assets/document/publications/reports/annual/arFY{y}/Stats/Eng/Chapter-2.pdf",
        f"https://archive.sbp.org.pk/reports/annual/arFY{y}/Stats/Eng/Chapter-2.pdf", f"https://www.sbp.org.pk/reports/annual/arFY{y}/Stats/Eng/Chapter-2.pdf",
        f"https://www.sbp.org.pk/assets/document/publications/stats-arfy{y}-Chapter-2.pdf"]

# Exact PBS file names for the remaining annual HS8 files (from the External Trade Statistics page)
U["pbs_trade_imp_hs8_2020-2021.txt"] = [B7 + "IMPORT-BY-COMMODITIES-AND-COUNTRIES-2020-21.txt"]
U["pbs_trade_exp_hs8_2020-2021.txt"] = [B7 + "EXPORT-BY-COMMODITIES-AND-COUNTRIES-2020-21-1.txt"]
U["pbs_trade_exp_hs8_2016-2017.txt"] = [B7 + "EXPORTS-BY-COMMODITIES-AND-COUNTRIES-PAKISTAN-2016-2017-2.txt"]
U["pbs_trade_imp_hs8_2016-2017.txt"] = [B7 + "IMPORTS-BY-COMMODITIES-AND-COUNTRIES-PAKISTAN-2016-2017.txt"]
# Pakistan Economic Survey agriculture chapters (holding-wise farm credit, full fiscal years FY08-FY10)
for yy in ["09", "10", "11"]:
    U[f"pes_20{int(yy)-1:02d}-{yy}_agriculture.pdf"] = [f"https://www.finance.gov.pk/survey/chapter_{yy}/02_Agriculture.pdf", f"https://www.finance.gov.pk/survey/chapter_{yy}/02-Agriculture.pdf",
        f"https://www.finance.gov.pk/survey/chapters_{yy}/02_Agriculture.pdf", f"https://www.finance.gov.pk/survey/chapters_{yy}/02-Agriculture.pdf",
        f"https://www.finance.gov.pk/survey/chapter_{yy}/2_agriculture.pdf", f"https://www.finance.gov.pk/survey/chapters_{yy}/2-Agriculture.pdf"]

# FY20 imports: PBS's 2020-21 file (named IMPORT-, singular) prints 2019-20 as its comparison year
U["pbs_trade_imp_hs8_2020-2021.txt"] = [B7 + "IMPORT-BY-COMMODITIES-AND-COUNTRIES-2020-21.txt"]
U["pbs_trade_exp_hs8_2020-2021.txt"] = [B7 + "EXPORT-BY-COMMODITIES-AND-COUNTRIES-2020-21-1.txt"]
# FY08 and FY09 farm credit by holding: SBP district-wise releases, and annual-report supplements FY10-FY12
A = "https://www.sbp.org.pk/acd/"
U["sbp_agcredit_fy08.pdf"] = [A + "District-Details-Jul-08.pdf", A + "District-Details-Jun-08.pdf"]
U["sbp_agcredit_fy09.pdf"] = [A + n for n in ["District-Details-Jun-09.pdf", "District-Details-Jul-09.pdf", "District-Details-June-09.pdf", "DWD-Jun-09.pdf", "DWD-June09.pdf", "DWD-Jun09.pdf"]]
U["sbp_agcredit_fy10.pdf"] = [A + "District-Details-Jun-10.pdf"]
for y in (9, 10, 11, 12):
    yy = f"{y:02d}"
    U[f"sbp_ar_fy{yy}_stats_ch2.pdf"] = [h + f"/reports/annual/{d}{yy}/{t}" for h in ("https://archive.sbp.org.pk", "https://www.sbp.org.pk", "https://www.sbp.org.pk/assets/document/publications")
        for d in ("arFY", "arfy") for t in ("Stats/Eng/Chapter-2.pdf", "Stats/Chapter-2.pdf", "Vol-II/Chapter-2.pdf", "Stats/Chp-2.pdf", "Stats/Real.pdf")]
U["sbp_ar_fy09_ch2.pdf"] = ["https://archive.sbp.org.pk/reports/annual/arFY09/Chp-2.pdf"]
U["sbp_ar_fy10_ch2.pdf"] = ["https://www.sbp.org.pk/assets/document/publications/reports/annual/arFY10/Real.pdf"]
only=sys.argv[1:]  # optional: fetch only these names
for fn,us in U.items():
    if only and fn not in only: continue
    if os.path.exists(f'{D}/{fn}') or os.path.exists(f'{D}/{fn[:-4]}.txt.gz'): continue
    tmp=f'/tmp/{fn}'
    for u in us:
        if fetch(u,tmp):
            n=os.path.getsize(tmp)
            if n>40e6:
                subprocess.run(['pdftotext','-layout',tmp,f'/tmp/{fn}.txt'],check=False)
                with open(f'/tmp/{fn}.txt','rb') as a, gzip.open(f'{D}/{fn[:-4]}.txt.gz','wb') as b: shutil.copyfileobj(a,b)
                log(f'ok-text {fn} {n}')
            else:
                shutil.move(tmp,f'{D}/{fn}'); log(f'ok {fn} {n}')
            break

if only: sys.exit()  # named files only: skip the crawls

# Crawl index pages for linked tables (primary sources for the farming, tehsil-boundary and trade panels)
import re, html as H
CRAWL = [("https://www.pbs.gov.pk/agriculture-census/", "data_raw/agcensus24", r"\.(pdf|xlsx|xls)$"),
         ("https://www.sbp.org.pk/economic-data/agriculture-credit-data-district-wise", "data_raw/sbp_agcredit", r"\.(pdf|xlsx|xls)$"),
         ("https://data.humdata.org/dataset/cod-ab-pak", "data_raw/ocha_cod_ab", r"\.(zip|json|geojson)(\?|$)"),
         ("https://www.pbs.gov.pk/trade-detail/", "data_raw/pbs_trade", r"\.(pdf|xlsx|xls|zip)$"),
         ("https://www.pbs.gov.pk/external-trade-statistics/", "data_raw/pbs_trade", r"\.(xlsx|xls|zip)$"),
         ("https://www.pbs.gov.pk/content/time-series-data-historical-data-8-digit-level", "data_raw/pbs_trade_hist", r"\.(xlsx|xls|zip|pdf)$"),
         ("https://www.pbs.gov.pk/time-series-data-historical-data-8-digit-level/", "data_raw/pbs_trade_hist", r"\.(xlsx|xls|zip|pdf)$")]
only_crawl = os.environ.get("CRAWL_ONLY")
for page, dd, pat in CRAWL:
    if only_crawl and only_crawl not in page: continue
    os.makedirs(dd, exist_ok=True)
    try:
        with urllib.request.urlopen(urllib.request.Request(page, headers=HDR), timeout=120) as r: htm = r.read().decode("utf8", "ignore")
        open(f"{dd}/_index.html", "w").write(htm)
    except Exception as e: log(f"crawl fail {page} {e}"); continue
    links = sorted({urllib.parse.urljoin(page, H.unescape(h)) for h in re.findall(r'href=["\']([^"\']+)["\']', htm)})
    links = [u for u in links if re.search(pat, u.split("#")[0], re.I)]
    log(f"crawl {page}: {len(links)} files")
    for u in links:
        name = re.sub(r"[^A-Za-z0-9._-]", "_", urllib.parse.unquote(u.split("?")[0].rstrip("/").rsplit("/", 1)[-1]))[-120:]
        dest = f"{dd}/{name}"
        if os.path.exists(dest): continue
        try:
            with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/?=&%"), headers=HDR), timeout=300) as r, open(dest, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
            if os.path.getsize(dest) > 95e6: os.remove(dest); log(f"too big {u}"); continue
            log(f"ok {dest} {os.path.getsize(dest)}")
        except Exception as e:
            log(f"fail {u} {e}")
            if os.path.exists(dest): os.remove(dest)

# OCHA COD-AB boundaries for Pakistan (tehsils = admin level 3), via HDX's CKAN API
import json as _json
try:
    od = "data_raw/ocha_cod_ab"; os.makedirs(od, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request("https://data.humdata.org/api/3/action/package_show?id=cod-ab-pak", headers=HDR), timeout=120) as r: pk = _json.load(r)
    _json.dump(pk, open(f"{od}/package.json", "w"), indent=1)
    for res in pk["result"]["resources"]:
        u, nm = res.get("url", ""), res.get("name", "")
        log(f"hdx resource {nm} {res.get('format')} {res.get('size')} {u}")
        if not re.search(r"geojson|shp|gdb|gpkg|zip", (nm + u).lower()): continue
        dest = f"{od}/" + re.sub(r"[^A-Za-z0-9._-]", "_", urllib.parse.unquote(u.split("?")[0].rsplit("/", 1)[-1]))[-100:]
        if os.path.exists(dest): continue
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=HDR), timeout=600) as r, open(dest, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
            sz = os.path.getsize(dest)
            if sz > 95e6:
                # keep only admin-3 layers from a large zip
                import zipfile
                with zipfile.ZipFile(dest) as z:
                    for n in z.namelist():
                        if re.search(r"adm3", n, re.I): z.extract(n, od)
                os.remove(dest); log(f"extracted adm3 from {u}")
            else: log(f"ok {dest} {sz}")
        except Exception as e:
            log(f"fail {u} {e}")
            if os.path.exists(dest): os.remove(dest)
except Exception as e: log(f"hdx fail {e}")

# SBP agriculture credit, district-wise: the page lists its files from a JSON catalogue
try:
    sd = "data_raw/sbp_agcredit"; os.makedirs(sd, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request("https://www.sbp.org.pk/assets/dt_collection_75160/econmicMainDataNew.json", headers=HDR), timeout=120) as r: cat = _json.load(r)
    def walk(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items(): yield from walk(v, path + "/" + str(k))
        elif isinstance(o, list):
            for v in o: yield from walk(v, path)
        elif isinstance(o, str) and re.search(r"\.(pdf|xlsx?|zip)$", o, re.I): yield path, o
    hits = sorted({u for p, u in walk(cat) if re.search(r"agri|acd|district", p + u, re.I)})
    _json.dump([u for u in hits], open(f"{sd}/_files.json", "w"), indent=0)
    log(f"sbp catalogue: {len(hits)} candidate files")
    for u in hits:
        if not u.startswith("http") or not re.search(r"dist|dwd|dws|pws|province", u, re.I): continue
        u2 = urllib.parse.urljoin("https://www.sbp.org.pk/", u)
        dest = f"{sd}/" + re.sub(r"[^A-Za-z0-9._-]", "_", urllib.parse.unquote(u2.rsplit("/", 1)[-1]))[-100:]
        if os.path.exists(dest): continue
        try:
            with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u2, safe=":/?=&%"), headers=HDR), timeout=300) as r, open(dest, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
            with open(dest, "rb") as fh: head = fh.read(8)
            if head[:4] not in (b"%PDF", b"PK\x03\x04", b"\xd0\xcf\x11\xe0"): os.remove(dest); log(f"not a file {u2}"); continue
            log(f"ok {dest} {os.path.getsize(dest)}")
        except Exception as e: log(f"fail {u2} {e}")
except Exception as e: log(f"sbp catalogue fail {e}")

# PBS trade portal (trade.data.gov.pk): keep its pages and scripts to find the data endpoints
try:
    td = "data_raw/pbs_trade_portal"; os.makedirs(td, exist_ok=True)
    for pg in ["Home/Exports", "Home/Imports", "Home/Bulletin", "Home/About"]:
        with urllib.request.urlopen(urllib.request.Request("https://trade.data.gov.pk/" + pg, headers=HDR), timeout=120) as r: h = r.read().decode("utf8", "ignore")
        open(f"{td}/{pg.replace('/', '_')}.html", "w").write(h)
        for js in set(re.findall(r'src=["\']([^"\']+\.js[^"\']*)', h)):
            u = urllib.parse.urljoin("https://trade.data.gov.pk/" + pg, js); dest = f"{td}/" + re.sub(r"[^A-Za-z0-9._-]", "_", u.split("?")[0].rsplit("/", 1)[-1])
            if os.path.exists(dest) or "jquery" in u or "bootstrap" in u: continue
            with urllib.request.urlopen(urllib.request.Request(u, headers=HDR), timeout=60) as r, open(dest, "wb") as f: shutil.copyfileobj(r, f)
    log("trade portal pages saved")
except Exception as e: log(f"trade portal fail {e}")
