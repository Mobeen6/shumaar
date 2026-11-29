import json,numpy as np,sys
S=sys.argv[1]; d=json.load(open(f'{S}/shumaar/districts.json')); a=json.load(open(f'{S}/build/asset_index.json')); m=json.load(open(f'{S}/build/asset_fid.json'))
V=d['vals']; I=d['inds']
oldtop=sorted([f for f in V if V[f].get('cr_risk')],key=lambda f:-V[f]['cr_risk'][0])[:15]
for f in V:
    if 'wealth' in V[f]: del V[f]['wealth']
for f,(c,v,n) in m.items(): V[f]['wealth']=[v,n]
I['wealth'].update(unit='score',orig=f"Household asset index (DHS wealth-index method): first principal component of {len(a['vars'])} household items in PSLM 2019-20 (durables, phones and internet, floor, roof, walls, cooking and lighting fuel, people per room, land, livestock and property), with survey weights. Water and sanitation are left out because the site compares districts on them. District value = average over people; national average 0, SD 1 across people.",
  check=f"Built by Shumaar from {a['n_hh']:,} PSLM 2019-20 household records; first component explains {a['share_var']*100:.0f}% of variation (DHS indices usually 10-20%). Correlates 0.83 with Meta's relative wealth index and 0.66 with night light per person across districts (Spearman).")
d['pc1']=round(a['share_var'],3)
for c,L in d['lens'].items():
    fs=[f for f in V if V[f].get('wealth') and V[f].get(c) and V[f][c][0] is not None]
    x=np.array([V[f]['wealth'][0] for f in fs]); y=np.array([V[f][c][0] for f in fs])
    b=np.polyfit(x,y,2)[::-1]; e=b[0]+b[1]*x+b[2]*x*x; r=y-e
    old=dict(L); d['lens'][c]={'b':[round(v,3) for v in b],'r2':round(1-r.var()/y.var(),3),'sd':round(r.std(),2)}
    for f,ev in zip(fs,e):
        V[f][c]=V[f][c][:2]+[round(float(ev),2)]+V[f][c][3:]
    print(c,'r2',old['r2'],'->',d['lens'][c]['r2'])
fs=[f for f in V if V[f].get('cr_risk')]
def sc(c,inv=False):
    arr=np.array([V[f][c][0] for f in fs]); lo,hi=np.percentile(arr,[2,98]); s=np.clip((arr-lo)/(hi-lo)*10,0,10); return 10-s if inv else s
vul=(sc('wealth',True)+sc('food')+sc('toilet'))/3
for f,v in zip(fs,vul):
    V[f]['cr_vul'][0]=round(float(v),2)
    g=(max(V[f]['cr_haz'][0],.1)*max(v,.1)*max(V[f]['cr_cop'][0],.1))**(1/3); V[f]['cr_risk'][0]=round(float(g),2)
newtop=sorted(fs,key=lambda f:-V[f]['cr_risk'][0])[:15]
G=json.load(open(f'{S}/shumaar/districts.geojson'))['features']; nm=lambda f:G[int(f)]['properties']['n']
print('flood top15 overlap',len(set(oldtop)&set(newtop))); print('new top10',[(nm(f),V[f]['cr_risk'][0]) for f in newtop[:10]])
print('old top10',[nm(f) for f in oldtop[:10]])
json.dump(d,open(f'{S}/shumaar/districts.json','w'),separators=(',',':'),ensure_ascii=False)
