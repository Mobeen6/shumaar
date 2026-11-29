import json,re,difflib,numpy as np,sys
S=sys.argv[1]
a=json.load(open(f'{S}/build/asset_index.json')); d=json.load(open(f'{S}/shumaar/districts.json'))
g=json.load(open(f'{S}/shumaar/districts.geojson'))['features']; fn={str(i):x['properties']['n'] for i,x in enumerate(g)}
oldn={f:v['wealth'][1] for f,v in d['vals'].items() if v.get('wealth')}
SPLIT={107:['Chitral Lower','Chitral Upper'],114:['Kohistan Lower','Kohistan Upper','Kolai Palas Kohistan'],424:['Killa Abdullah','Chaman'],429:['Sibi','Lehri']}
LAB={101:'abbottabad'}
import pandas as pd
lab=pd.read_stata(f'{S}/pslm20/stata data/secf1.dta',iterator=True).value_labels()['district']
norm=lambda s:re.sub(r'[^a-z]','',s.lower())
m={}
for code,(v,n) in a['dist'].items():
    code=int(code); c=[f for f,k in oldn.items() if k==n]
    if code in SPLIT: fids=[f for f in c if fn[f] in SPLIT[code]]
    elif len(c)==1: fids=c
    else:
        best=difflib.get_close_matches(norm(lab[code]),[norm(fn[f]) for f in c],n=1,cutoff=0); fids=[f for f in c if norm(fn[f])==best[0]]
    for f in fids: m[f]=(code,v,n)
print(len(m),'districts mapped; unmapped old:',[fn[f] for f in oldn if f not in m])
json.dump({f:[c,v,n] for f,(c,v,n) in m.items()},open(f'{S}/build/asset_fid.json','w'))
old=np.array([d['vals'][f]['wealth'][0] for f in m]); new=np.array([m[f][1] for f in m])
from scipy.stats import spearmanr
print('r',np.corrcoef(old,new)[0,1].round(3),'rho',round(spearmanr(old,new)[0],3))
for c in ['lit','oosc','imm','sba','food','toilet','mpi_h','rwi','nl_pc','cons','solid','net']:
    fs=[f for f in m if d['vals'][f].get(c) and d['vals'][f][c][0] is not None]
    if len(fs)<50: continue
    y=[d['vals'][f][c][0] for f in fs]
    print(c,len(fs),'old',round(spearmanr([d['vals'][f]['wealth'][0] for f in fs],y)[0],3),'new',round(spearmanr([m[f][1] for f in fs],y)[0],3))
r=sorted(m.items(),key=lambda x:x[1][1]); print('lowest',[(fn[f],x[1]) for f,x in r[:6]]); print('highest',[(fn[f],x[1]) for f,x in r[-6:]])
