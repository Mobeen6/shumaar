# Design effects for district percentages, PSLM 2019-20 (Taylor linearisation, strata = district x urban/rural, clusters = PSU)
import pandas as pd,numpy as np,json,sys
P=sys.argv[1]; rd=lambda f,**k: pd.read_stata(f'{P}/{f}.dta',convert_categoricals=False,**k)
w=rd('weight_file')[['psu','weights']]
pl=rd('plist',columns=['hhcode','idc','psu','district','region','age','sb1q4'])
c1=rd('secc1',columns=['hhcode','idc','sc1q1a','sc1q2a','sc1q3a','sc1q01'])
f1=rd('secf1',columns=['hhcode','psu','district','region','sf1q08','sf1q11_1a']); f2=rd('secf2',columns=['hhcode','sf2q11','sf2q01'])
k=rd('seck'); j=rd('secj')
per=pl.merge(c1,on=['hhcode','idc'],how='left').merge(w,on='psu')
hh=f1.merge(f2,on='hhcode').merge(w,on='psu')
D={}
a=per[per.age>=10]; D['lit']=(a,((a.sc1q1a==1)&(a.sc1q2a==1)&(a.sc1q3a==1)).astype(float))  # PBS: read, write and simple sums
a=per[(per.age>=5)&(per.age<=16)]; D['oosc']=(a,(a.sc1q01!=3).astype(float))
D['net']=(hh,(hh.sf1q11_1a==1).astype(float)); D['toilet']=(hh,(hh.sf2q11==1).astype(float))
D['solid']=(hh,hh.sf1q08.isin([1,6,7,8]).astype(float))
kc=[c for c in k.columns if c.startswith('c0')]; kk=k.merge(w,on='psu'); D['food']=(kk,((kk[kc]==1).sum(axis=1)>=4).astype(float))
jj=j.merge(w,on='psu'); jj=jj[jj.sjaq01.isin([1,2])] if 'sjaq01' in jj else jj
D['sba']=(jj,jj.sjaq10.isin([2,5,6,8]).astype(float))
def deff(df,y):
    df=df.assign(y=y.values,st=df.district*10+df.region)
    out={}
    for d,g in df.groupby('district'):
        W=g.weights.sum(); p=(g.weights*g.y).sum()/W; n=len(g)
        if n<30 or p<=0 or p>=1: continue
        g=g.assign(z=g.weights*(g.y-p)/W); cl=g.groupby(['st','psu']).z.sum().reset_index()
        v=0
        for s,c in cl.groupby('st'):
            m=len(c)
            if m>1: v+=m/(m-1)*((c.z-c.z.mean())**2).sum()
        out[int(d)]=(round(100*p,1),n,v/(p*(1-p)/n))
    return out
res={}
for name,(df,y) in D.items():
    o=deff(df,y); ds=np.array([x[2] for x in o.values()])
    res[name]={'median':round(float(np.median(ds)),2),'p25':round(float(np.percentile(ds,25)),2),'p75':round(float(np.percentile(ds,75)),2),'dist':{k:list(v[:2]) for k,v in o.items()}}
    print(name,len(o),'median deff',res[name]['median'],'IQR',res[name]['p25'],res[name]['p75'])
json.dump(res,open(sys.argv[2],'w'))
