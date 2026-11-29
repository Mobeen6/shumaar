# Shumaar: household asset index from PSLM 2019-20 microdata (DHS wealth-index method, Rutstein & Johnson 2004).
import pandas as pd, numpy as np, json, sys
P=sys.argv[1]  # folder with the PSLM 2019-20 .dta files
rd=lambda f,**k: pd.read_stata(f'{P}/{f}.dta',convert_categoricals=False,**k)
f1=rd('secf1'); f2=rd('secf2'); h=rd('sech'); g=rd('secg'); w=rd('weight_file'); ros=rd('roster',columns=['hhcode','idc'])
hh=f1[['hhcode','psu','province','region','district']].copy()
hh=hh.merge(w[['psu','weights']],on='psu',how='left')
hh=hh.merge(ros.groupby('hhcode').size().rename('hhsize').reset_index(),on='hhcode',how='left')
X=pd.DataFrame({'hhcode':hh.hhcode})
DUR={1:'radio',2:'tv',3:'lcd',4:'fridge',5:'freezer',6:'washer',7:'dryer',8:'ac',9:'cooler',10:'fan',11:'stove',12:'range',
 13:'microwave',14:'sewing',16:'iron',17:'filter',18:'donkeypump',19:'turbine',20:'chair',21:'table',22:'ups',23:'generator',
 24:'solar',25:'heater',26:'geyser',27:'bicycle',28:'motorcycle',29:'rickshaw',30:'car',31:'van',33:'tractor',34:'watch',35:'cart'}
own=h[h.itc.isin(DUR)].assign(v=1).pivot_table(index='hhcode',columns='itc',values='v',aggfunc='max')
for k,n in DUR.items(): X['d_'+n]=X.hhcode.map(own[k] if k in own else {}).fillna(0)
for c,n in [('a','internet'),('b','mobile'),('c','landline'),('d','computer'),('e','laptop'),('f','tablet')]:
    X['c_'+n]=(f1['sf1q11_1'+c]==1).astype(float).values
def cat(s,codes,pre):
    for name,cs in codes.items(): X[pre+name]=s.isin(cs).astype(float).values
cat(f1.sf1q05,{'earth':[1,2],'tiles':[3,4],'cement':[5],'brick':[6]},'fl_')
cat(f1.sf1q06,{'rcc':[1],'wood':[2],'sheet':[3],'tiron':[4]},'rf_')
cat(f1.sf1q07,{'burnt':[1],'mud':[2],'stone':[5]},'wl_')
cat(f1.sf1q08,{'wood':[1],'gas':[2],'lpg':[3],'elec':[5],'dung':[6,7]},'ck_')
cat(f1.sf1q10,{'elec':[1],'solar':[2]},'lt_')
cat(f2.sf2q01,{'piped':[1,8],'handpump':[2,9],'motor':[3,10],'well':[4,5,11,12],'surface':[6,7,13,14,15],'bottled':[16,18],'tanker':[17]},'wt_')
cat(f2.sf2q11,{'none':[1],'sewer':[3],'septic':[4],'drain':[2],'pit':[5,6,7,8]},'tl_')
X['tl_shared']=(f2.sf2q15==1).astype(float).values
rooms=f1.sf1q04.where(f1.sf1q04>0).values
X['pers_room']=(hh.hhsize.values/rooms)
G={1:'agland',4:'cattle',5:'goats',7:'poultry',8:'plot',9:'ownhouse',10:'shop'}
gg=g[g.itc.isin(G)].assign(v=(g.sgaq01==1).astype(float)).pivot_table(index='hhcode',columns='itc',values='v',aggfunc='max')
for k,n in G.items(): X['g_'+n]=X.hhcode.map(gg[k]).fillna(0)
X=X.set_index('hhcode'); X['pers_room']=X.pers_room.fillna(X.pers_room.median())
keep=[c for c in X if (0.005<X[c].mean()<0.995 or c=='pers_room') and not c.startswith(('wt_','tl_'))]  # water and sanitation left out: the site compares districts on them
Z=X[keep]; wt=hh.set_index('hhcode').weights.reindex(Z.index).values
mu=np.average(Z,axis=0,weights=wt); sd=np.sqrt(np.average((Z-mu)**2,axis=0,weights=wt))
Zs=(Z-mu)/sd; C=np.cov(Zs.T,aweights=wt); ev,vec=np.linalg.eigh(C); v1=vec[:,-1]
if v1[keep.index('d_fridge')]<0: v1=-v1
score=Zs.values@v1; pw=wt*hh.set_index('hhcode').hhsize.reindex(Z.index).values
m=np.average(score,weights=pw); s=np.sqrt(np.average((score-m)**2,weights=pw)); score=(score-m)/s   # person-weighted national mean 0, SD 1
out=hh.set_index('hhcode').reindex(Z.index).assign(score=score,pw=pw)
dist=out.groupby('district').apply(lambda x:pd.Series({'v':np.average(x.score,weights=x.pw),'n':len(x)}))
prov=out.groupby('province').apply(lambda x:np.average(x.score,weights=x.pw))
res={'share_var':float(ev[-1]/ev.sum()),'n_hh':int(len(Z)),'vars':keep,
     'loadings':dict(zip(keep,np.round(v1,4).tolist())),'dist':{int(k):[round(r.v,3),int(r.n)] for k,r in dist.iterrows()},
     'prov':{int(k):round(float(v),3) for k,v in prov.items()},
     'quintile_cuts':np.round(np.quantile(score,[.2,.4,.6,.8]),3).tolist()}
json.dump(res,open(sys.argv[2],'w'),indent=1)
print(len(keep),'variables',res['n_hh'],'households; first component explains',round(res['share_var']*100,1),'%')
print(sorted(res['loadings'].items(),key=lambda x:-x[1])[:12]); print(sorted(res['loadings'].items(),key=lambda x:x[1])[:8]); print(res['prov'])
