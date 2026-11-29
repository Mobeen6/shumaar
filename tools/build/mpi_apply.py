import json,sys,numpy as np
S=sys.argv[1]; d=json.load(open(f'{S}/shumaar/districts.json')); r=json.load(open(f'{S}/build/mpi.json')); m=json.load(open(f'{S}/build/asset_fid.json'))
V=d['vals']; I=d['inds']; got=0
for f in V:
    for c in ('mpi_h','mpi'): V[f].pop(c,None)
for f,(c,_,_) in m.items():
    x=r['dist'].get(str(float(c))) or r['dist'].get(str(c))
    if not x: continue
    n=int(x['n']); V[f]['mpi_h']=[x['H'],n]; V[f]['mpi']=[round(x['M'],3),n]; got+=1
# province rows: official published figures (Planning Commission, UNDP and OPHI 2024); ICT from district replication
pv=r['prov']; ict=[x for k,x in r['dist'].items() if int(float(k))==212][0]
d['prov']['mpi_h']={'Pakistan':30.5,'Punjab':19.9,'Sindh':40.3,'Khyber Pakhtunkhwa':39.8,'Balochistan':60.2,'Islamabad ICT':2.6}
d['prov']['mpi']={'Pakistan':0.146,'Punjab':0.090,'Sindh':0.200,'Khyber Pakhtunkhwa':0.193,'Balochistan':0.303,'Islamabad ICT':round(ict['M'],3)}
desc="Pakistan's national MPI method (Planning Commission, UNDP and OPHI, 2024): 14 indicators in education (years of schooling, child attendance 6-11, school quality), health (immunisation, antenatal care, assisted delivery) and living standards (water, sanitation, walls, overcrowding, electricity, cooking fuel, assets, land and livestock); poor if deprived in a third or more of weighted indicators. Replicated from PSLM 2019-20 microdata."
I['mpi_h'].update(orig="Share of people who are multidimensionally poor. "+desc,
  check="Replication matches the official 2019-20 results: Pakistan 29.7% vs 30.5% (29.6% harmonised), urban 10.5 vs 10.5, KP 39.6 vs 39.8, Punjab 19.5 vs 19.9, Sindh 38.9 vs 40.3, Balochistan 58.0 vs 60.2; Islamabad 2.9 vs 2.6, Bajaur 86.8 vs 87.4, Sherani 92.8 vs 95.1. Province figures shown are the official ones.")
I['mpi'].update(orig="Adjusted headcount ratio (M0 = share poor x average intensity). "+desc, check=I['mpi_h']['check'].replace('29.7% vs 30.5% (29.6% harmonised)','MPI 0.141 vs 0.146; headcount 29.7% vs 30.5%'))
json.dump(d,open(f'{S}/shumaar/districts.json','w'),separators=(',',':'),ensure_ascii=False)
print('districts',got)
