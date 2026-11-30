# Early childhood mortality from MICS 6 birth histories (DHS/MICS synthetic-cohort method, 0-4 years before interview):
# neonatal, post-neonatal, infant, child (1-4), under-5 per 1,000 live births, by province and division,
# with jackknife standard errors (20 groups of clusters). Reproduces the published Punjab and Sindh figures.
import pyreadstat,numpy as np,pandas as pd,json,sys
B=sys.argv[1]; SEG=[(0,1),(1,3),(3,6),(6,12),(12,24),(24,36),(36,48),(48,60)]
def load(p):
    dv='hh7' if p=='Punjab' else 'HH7'
    cols=['BH4C','BH5','BH9C','WDOI','wmweight','psu','HH6',dv]+(['division'] if p!='Balochistan' else [])
    bh,m=pyreadstat.read_sav(B+f'm6_{p}/bh.sav',usecols=cols)
    bh=bh.rename(columns={dv:'dist'}); bh['dlab']=bh.dist.map(m.variable_value_labels[dv])
    bh['vlab']=bh.division.map(m.variable_value_labels['division']) if 'division' in bh else None
    return bh
def rates(b):
    t2=b.WDOI.values; t1=t2-60; B0=b.BH4C.values; d=np.where(b.BH5.values==2,b.BH9C.values,np.inf); w=b.wmweight.values; q=[]
    for a,z in SEG:
        A=(B0>=t1-z)&(B0<t1-a); Bc=(B0>=t1-a)&(B0<t2-z); C=(B0>=t2-z)&(B0<t2-a)
        wE=np.where(Bc,1.0,np.where(A|C,0.5,0.0)); wD=np.where(Bc|C,1.0,np.where(A,0.5,0.0))   # cohort C deaths at full weight (all fall before interview)
        E=(w*wE*(d>=a)).sum(); D=(w*wD*((d>=a)&(d<z))).sum(); q.append(D/E if E>0 else np.nan)
    p=np.cumprod(1-np.array(q)); return np.array([q[0],1-p[3]-q[0],1-p[3],1-p[7]/p[3],1-p[7]])*1000
K=['nmr','pnmr','imr','cmr','u5mr']
def est(b,G=20):
    full=rates(b); ps=b.psu.unique(); rng=np.random.default_rng(1); grp=dict(zip(ps,rng.permutation(len(ps))%G))
    g=b.psu.map(grp).values; reps=np.array([rates(b[g!=k]) for k in range(G)])
    se=np.sqrt((G-1)/G*((reps-reps.mean(0))**2).sum(0))
    births=int(((b.WDOI-b.BH4C)<60).sum())
    return {**{k:round(float(v),1) for k,v in zip(K,full)},**{k+'_se':round(float(s),1) for k,s in zip(K,se)},'births_0_4':births}
res={'prov':{},'div':{},'dist':{}}
for p in ['Punjab','Sindh','Khyber_Pakhtunkhwa','Balochistan']:
    b=load(p); res['prov'][p]=est(b); print(p,res['prov'][p])
    if b.vlab is not None:
        for v,g in b.groupby('vlab'): res['div'][f'{p}|{v}']=est(g)
    for v,g in b.groupby('dlab'): res['dist'][f'{p}|{v}']=est(g,10)
json.dump(res,open(sys.argv[2],'w'))
print('\nDivisions (U5MR ± 1.96 SE):'); [print(' ',k,v['u5mr'],'±',round(1.96*v['u5mr_se'],1),'births',v['births_0_4']) for k,v in res['div'].items()]
u=[1.96*v['u5mr_se'] for v in res['dist'].values()]; print('\nDistricts: median U5MR margin ±',round(float(np.median(u)),1),'; under ±15:',sum(x<15 for x in u),'of',len(u))
