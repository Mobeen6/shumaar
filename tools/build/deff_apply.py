import json,sys,numpy as np,re
S=sys.argv[1]; d=json.load(open(f'{S}/shumaar/districts.json')); r=json.load(open(f'{S}/build/deff.json'))
M={k:v['median'] for k,v in r.items()}
FAM={'person':round(float(np.median([M['lit'],M['oosc']])),1),'household':round(float(np.median([M['net'],M['toilet'],M['solid'],M['food']])),1),'subgroup':M['sba']}
# measured indicator -> same definition in other rounds and HIES
SAME={'lit':['lit','p07_lit','p09_lit','p13_lit','p15_lit','h_lit','p_lit'],'oosc':['oosc','p07_oosc','p09_oosc','p13_oosc','p15_oosc','h_oosc'],
      'solid':['solid','p07_solid','p09_solid','p13_solid','p15_solid'],'toilet':['toilet'],'net':['net'],'food':['food','h_food'],'sba':['sba','inst','p_inst']}
HH={'water','piped','solar','remit','lhw','mpi_h','h_solar','mc_hw','mc_ecoli'}
SUB={'imm','p07_imm','p09_imm','p13_imm','p15_imm','h_imm','h_cpr','mc_cmar','mc_happy','mc_breg','mc_anx','mc_dep','mc_fdif','mc_disc','mc_read','mc_num',
     'fe_wnone','fe_wsec','ms_nomore','ms_cp','ms_lastboy','lfw_l','lfw_nf','lfw_sec'}
how={}
for c,i in d['inds'].items():
    if not str(i.get('unit','')).startswith('%') or i.get('noN') or i.get('tier')!='computed': continue
    hit=[k for k,v in SAME.items() if c in v]
    if hit: i['deff']=M[hit[0]]; how[c]='measured ('+hit[0]+')'
    elif c in HH: i['deff']=FAM['household']; how[c]='household'
    elif c in SUB: i['deff']=FAM['subgroup']; how[c]='subgroup'
    else: i['deff']=FAM['person']; how[c]='person'
d['deff']={'src':'Estimated from PSLM 2019-20 microdata: Taylor linearisation, strata = district x urban/rural, clusters = PSU; median across districts.','measured':M,'family':FAM}
json.dump(d,open(f'{S}/shumaar/districts.json','w'),separators=(',',':'),ensure_ascii=False)
import collections; print(FAM); print(collections.Counter(how.values()))
print({c:h for c,h in how.items() if h=='person'})
