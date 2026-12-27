"""District crime layers from PBS's district crime reports for 2024 (Punjab, Sindh, Khyber Pakhtunkhwa), per 100,000
people (Census 2023). Source files: data_raw/docs/pbs_crime_district_<prov>.xlsx, sheet "2024", from
pbs.gov.pk/wp-content/uploads/2020/07/ (Punjab.xlsx, Sindh.xlsx, KP.xlsx); compiled by PBS from provincial police.

Balochistan is left out: its police report only for "A areas", while most of the province is policed by the
Levies, so district counts there are a fraction of crime. Islamabad and Gilgit-Baltistan are not in these files.
Police districts are matched to the 2023 map: Kot Addu is added to Muzaffargarh; Karachi City police district to
South Karachi; Keamari (not a separate 2023 map polygon) is left out; Kohistan KP to Kolai Palas; South Waziristan
Lower and Upper are added together. cr_mur keeps its Azad Kashmir values from the AJK police.
Reported crime depends on how readily police register cases (Punjab registers far more), so murder, the most
consistently recorded offence, is the safest comparison across provinces."""
import json, re, openpyxl
D = json.load(open("districts.json")); G = json.load(open("districts.geojson"))
poly = {}
for i, f in enumerate(G["features"]):
    if D["vals"][str(i)].get("c_pop"): poly[(f["properties"]["p"], f["properties"]["n"])] = i
ALIAS = {
 "Punjab": {"Nankana": "Nankana Sahib", "M.B.Din": "Mandi Bahauddin", "Bhakar": "Bhakkar", "T.T. Singh": "Toba Tek Singh",
            "D.G.Khan": "Dera Ghazi Khan", "Layyah": "Leiah", "Kot Addu": "Muzaffargarh", "Bahawanagar": "Bahawalnagar",
            "R.Y.Khan": "Rahim Yar Khan", "Wazirabad": "Gujranwala", "Muree": "Rawalpindi"},
 "Sindh": {"SOUTH": "South Karachi", "CITY": "South Karachi", "EAST": "East Karachi", "MALIR": "Malir Karachi",
           "KORANGI": "Korangi Karachi", "WEST": "West Karachi", "CNTR": "Central Karachi", "HYD": "Hyderabad",
           "T.A.Yar": "Tando Allahyar", "T.M.K": "Tando Muhammad Khan", "J/Shoro": "Jamshoro", "Kamber": "Kambar Shahdad Kot",
           "MIRPURKHAS": "Mirpur Khas", "UMERKOT": "Umer Kot", "THARPARKR": "Tharparkar", "SBA": "Shaheed Benazir Abad",
           "N.Feroze": "Naushahro Feroze", "Sukkar": "Sukkur"},
 "Khyber Pakhtunkhwa": {"Charsada": "Charsadda", "Orkzai": "Orakzai", "Battagram": "Batagram", "Kohistan KP": "Kolai Palas Kohistan",
            "Torghar": "Tor Ghar", "Lakki": "Lakki Marwat", "N.Waziristan": "North Waziristan", "D I Khan": "D. I. Khan",
            "S.Waziristan L": "South Waziristan", "S.Waziristan U": "South Waziristan", "Bunir": "Buner", "Dir Lower": "Lower Dir",
            "Dir Upper": "Upper Dir"},
}
FILES = {"Punjab": "punjab", "Sindh": "sindh", "Khyber Pakhtunkhwa": "kp"}
COLS = {"all": 2, "mur": 3, "kid": 8, "dac": 9, "rob": 10, "acc": 11, "mvt": 14}
agg, prov_tot, unmatched = {}, {}, []
for pv, fn in FILES.items():
    ws = openpyxl.load_workbook(f"data_raw/docs/pbs_crime_district_{fn}.xlsx", data_only=True)["2024"]
    for r in list(ws.iter_rows(values_only=True))[4:]:
        n = r[1].strip() if isinstance(r[1], str) else r[1]
        if not n or not isinstance(r[2], (int, float)): continue
        if re.match(r"(g\s*)?total", n, re.I):
            if re.match(r"g\s*total", n, re.I) or pv != "Sindh": prov_tot[pv] = {k: r[c] or 0 for k, c in COLS.items()}
            continue
        name = ALIAS[pv].get(n, n)
        i = poly.get((pv, name))
        if i is None: unmatched.append((pv, n)); continue
        a = agg.setdefault(i, {k: 0 for k in COLS})
        for k, c in COLS.items(): a[k] += r[c] or 0
print("unmatched police districts:", unmatched)
popp = D["prov"]["c_pop"]
L = [("mur", "cr_mur", "Murders reported per 100,000 people"),
     ("all", "crm_all", "All crimes reported to police per 100,000 people"),
     ("kid", "crm_kid", "Kidnappings and abductions reported per 100,000 people"),
     ("rob", "crm_rob", "Robberies and dacoities reported per 100,000 people"),
     ("mvt", "crm_mvt", "Motor vehicle thefts reported per 100,000 people")]
D["inds"].pop("crm_acc", None); D["prov"].pop("crm_acc", None)
for v in D["vals"].values():
    v.pop("crm_acc", None)
    if v.get("cr_mur") and v["cr_mur"][0] == 0: v.pop("cr_mur")  # Malakand: no figure, not a zero
SRC = "District crime reports for 2024 compiled by the Pakistan Bureau of Statistics from provincial police (Punjab, Sindh, Khyber Pakhtunkhwa); per 100,000 people, Census 2023."
CHK = "Police-registered cases, so they also reflect how readily police record crime. Balochistan's police cover only part of the province and are left out. Pakistan figure covers Punjab, Sindh and Khyber Pakhtunkhwa."
for k, code, lab in L:
    if code != "cr_mur":
        D["inds"][code] = {"label": lab, "src": "Police 2024 (PBS)", "theme": "Justice", "hb": None if k == "all" else True,
                           "unit": "per 100,000", "rural": False, "noN": True, "orig": SRC, "tier": "official", "check": CHK}
        for v in D["vals"].values(): v.pop(code, None)
    else:
        D["inds"][code].update(src="Police 2024 (PBS; AJK police)", orig=SRC + " Azad Kashmir from AJK police.", check=CHK)
    for i, a in agg.items():
        val = (a[k] + (a["dac"] if k == "rob" else 0)) / D["vals"][str(i)]["c_pop"][0] * 1e5
        D["vals"][str(i)][code] = [round(val, 1 if val >= 10 else 2), 99999]
    pr = {pv: round((t[k] + (t["dac"] if k == "rob" else 0)) / popp[pv] * 1e5, 1) for pv, t in prov_tot.items()}
    tot = sum(t[k] + (t["dac"] if k == "rob" else 0) for t in prov_tot.values()); pop = sum(popp[pv] for pv in prov_tot)
    pr["Pakistan"] = round(tot / pop * 1e5, 1)
    keep = {p: v for p, v in D["prov"].get(code, {}).items() if p not in pr and p != "Pakistan"} if code == "cr_mur" else {}
    D["prov"][code] = {**keep, **pr}
    print(code, D["prov"][code])
json.dump(D, open("districts.json", "w"), separators=(",", ":"), ensure_ascii=False)
print("districts with crime figures:", len(agg))
