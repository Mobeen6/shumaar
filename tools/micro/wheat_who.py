"""Who gains and who loses when wheat gets dearer. PBS HIES 2024-25 (or 2018-19 with HIES19=<folder>). Prints totals only.
Net position = wheat a household grew and kept (after the landlord's share and 4% for seed) - wheat it ate from its own crop - wheat and flour it bought.
1 kg flour is counted as 1 kg wheat. Quantities are held fixed, so costs are a first-round figure (families cut back when prices rise)."""
import glob,os,json,numpy as np,pandas as pd
R=os.environ.get('HIES19'); num=lambda s: pd.to_numeric(s,errors='coerce')
if R:
    g=lambda n: pd.read_stata(R+'/'+n,convert_categoricals=False)
    c=g('sec_6a.dta'); a=g('sec_10a.dta').rename(columns={'codes':'code'}); w=g('weight.dta').rename(columns={'psu':'pc'}); r=g('plist.dta')
    for d in (c,a,r): d['pc']=d.psu; d['hh']=d.hhcode.round().astype('int64')
    c=c.drop_duplicates(['hh','itc'])
else:
    g=lambda n: pd.read_stata([f for f in glob.glob('m/x/**/*.dta',recursive=True) if f.endswith(n)][0],convert_categoricals=False)
    c=g('sec_6a_consum_exp.dta'); a=g('sec_10a_agrisheet.dta'); w=g('weight.dta').rename(columns={'prcode':'pc'}); r=g('plist_roster.dta')
    for d in (c,a,r): d['pc']=d.prcode; d['hh']=d.prcode.astype('int64')*10000+d.hhno.astype('int64')
for k in 'q1 v1 q2 v2 q3 v3 q4 v4'.split(): c[k]=num(c[k]).fillna(0)
c['v']=c.v1+c.v2+c.v3+c.v4
T=c[c.itc.isin([1000,2000,4000,5000])].pivot_table(index='hh',columns='itc',values='v',aggfunc='sum').fillna(0)
H=c.groupby('hh')[['pc','province','region']].first(); H['exp']=(T[1000]*26+T[2000]*12+T[4000]*12+T[5000])/12
H['size']=r.groupby('hh').size(); H=H.join(w.set_index('pc').weight,on='pc'); print('hh',len(H),'lost',H[['exp','size','weight']].isna().any(axis=1).sum()); H=H.dropna(subset=['exp','size','weight']); H=H[H.exp>0]
f=c[c.itc.isin([11101,11102])].copy(); up=f.v1/f.q1.where(f.q1>0)
for i in (11101,11102):
    m=up[f.itc==i].median(); bad=(f.itc==i)&(f.q1>0)&((up<m/4)|(up>m*4)); print('price',i,round(m,1),'fixed',bad.sum(),'of',((f.itc==i)&(f.q1>0)).sum()); f.loc[bad,'q1']=f.v1[bad]/m
for q in ('q1','q2','q3','q4'): f[q]=f[q].clip(upper=600)
s=f.groupby('hh')[['q1','q2','q3','q4','v1']].sum(); H['buy']=s.q1*12; H['own']=s.q3*12; H['got']=(s.q2+s.q4)*12; H['vbuy']=s.v1
x=a[a.code==121].copy(); 
for k in ('s10c1','s10c2','s10c3','s10c4','s10c5'): x[k]=num(x[k])
x=x[(x.s10c3>0)]; x['kg']=x.s10c2*np.where(x.s10c1==2,40,1); x.loc[(x.s10c1==1)&(x.s10c3/x.s10c2>=1000/1),'kg']*=40
p=(x.s10c3/x.kg*40); med=p[p.between(500,8000)].median(); bad=~p.between(med/2.5,med*2.5); print('wheat rows',len(x),'median Rs/40kg',round(med),'quantity rebuilt from value',bad.sum()); x.loc[bad,'kg']=x.s10c3[bad]/med*40
x['keep']=(1-(x.s10c4.fillna(0)/x.s10c3)).clip(0,1); x['kept']=x.kg*x.keep
H['grew']=x.groupby('hh').kg.sum(); H['kept']=x.groupby('hh').kept.sum(); H=H.fillna({k:0 for k in ('buy','own','got','vbuy','grew','kept')})
W=H.weight; tot=lambda k:(H[k]*W).sum()
print('population m',round((H['size']*W).sum()/1e6,1),'hh m',round(W.sum()/1e6,1),'mean spend Rs/month',round(tot('exp')/W.sum()),'grew Mt',round(tot('grew')/1e9,1),'kept Mt',round(tot('kept')/1e9,1),'wheat eaten kg/person/yr',round((tot('buy')+tot('own')+tot('got'))/(H['size']*W).sum()))
H['sell']=np.where(H.kept>0,(H.kept*.96-H.own).clip(lower=0),0); H['net']=H.sell-H.buy; H['pw']=W*H['size']
H['pcx']=H.exp/H['size']; o=H.sort_values('pcx'); H['q']=(o.pw.cumsum()/o.pw.sum()*5).clip(upper=4.9999).astype(int)+1
H['grp']=np.where(H.net>10,'seller',np.where(H.net<-10,'buyer','neither')); H['farmer']=H.grew>0
PN={1:'KP',2:'Punjab',3:'Sindh',4:'Balochistan'}
def sh(d,wt='pw'): 
    t=d[wt].sum(); return [round(100*d[wt][d.grp==k].sum()/t,1) for k in ('seller','buyer','neither')]
o={'n':len(H),'nwheat':int(H.farmer.sum()),'all':sh(H),'all_hh':sh(H,'weight'),'rural':sh(H[H.region==1]),'urban':sh(H[H.region==2]),'farmers':sh(H[H.farmer]),'farmer_share_people':round(100*H.pw[H.farmer].sum()/H.pw.sum(),1),'farmer_share_rural':round(100*H.pw[H.farmer&(H.region==1)].sum()/H.pw[H.region==1].sum(),1)}
o['prov']={PN[k]:sh(H[H.province==k]) for k in PN}; o['prov_rural']={PN[k]:sh(H[(H.province==k)&(H.region==1)]) for k in PN}
o['quint']={int(k):sh(d) for k,d in H.groupby('q')}; o['quint_rural']={int(k):sh(d) for k,d in H[H.region==1].groupby('q')}
wm=lambda d,k:(d[k]*d.weight).sum()/d.weight.sum()
o['q_stats']={int(k):{'exp':round(wm(d,'exp')),'size':round(wm(d,'size'),1),'buy_kg_m':round(wm(d,'buy')/12,1),'own_kg_m':round(wm(d,'own')/12,1),'got_kg_m':round(wm(d,'got')/12,1),'sell_kg_y':round(wm(d,'sell')),'flour_share':round(100*(d.vbuy*d.weight).sum()/(d.exp*d.weight).sum(),1),
  'per10_cost':round(wm(d,'buy')/12*10),'per10_gain':round(wm(d,'sell')/12*10),'per10_net_pct':round(100*(d.net/12*10*d.weight).sum()/(d.exp*d.weight).sum(),2)} for k,d in H.groupby('q')}
S=H[H.sell>0].sort_values('sell',ascending=False); cs=(S.sell*S.weight).cumsum()/(S.sell*S.weight).sum(); ch=S.weight.cumsum()
o['conc']={'sellers_hh_pct':round(100*S.weight.sum()/W.sum(),1),'top10_of_sellers':round(100*cs[ch<=.1*ch.iloc[-1]].iloc[-1],1),'top20_of_sellers':round(100*cs[ch<=.2*ch.iloc[-1]].iloc[-1],1),'top1pct_all_hh':round(100*cs[ch<=.01*W.sum()].iloc[-1],1),'bottom50_sellers':round(100*(1-cs[ch<=.5*ch.iloc[-1]].iloc[-1]),1)}
b=pd.cut(H.sell,[-1,0,1000,4000,10000,1e12],labels=['none','<1t','1-4t','4-10t','>10t']); o['by_sale']={k:[round(100*H.weight[b==k].sum()/W.sum(),1),round(100*(H.sell*W)[b==k].sum()/(H.sell*W).sum(),1),round(wm(H[b==k],'sell')),int((b==k).sum())] for k in b.cat.categories}
o['farmers_buy_too']=round(100*H.pw[H.farmer&(H.buy>0)].sum()/H.pw[H.farmer].sum(),1); o['share_buy']=round(100*H.pw[H.buy>0].sum()/H.pw.sum(),1)
o['totals_mt']={k:round(tot(k)/1e9,2) for k in ('buy','own','got','sell','grew','kept')}
FL=float(os.environ.get('FL','60.4')); 
o['flour_hit']={'rs_per_kg':FL,'q':{int(k):[round(wm(d,'buy')/12*FL),round(100*(d.buy/12*FL*d.weight).sum()/(d.exp*d.weight).sum(),2)] for k,d in H.groupby('q')},'buyers_only_q':{int(k):[round(wm(d,'buy')/12*FL),round(100*(d.buy/12*FL*d.weight).sum()/(d.exp*d.weight).sum(),2)] for k,d in H[H.grp=='buyer'].groupby('q')},'all':[round(wm(H,'buy')/12*FL),round(100*(H.buy/12*FL*W).sum()/(H.exp*W).sum(),2)]}
# survey uncertainty: resample sampling areas within province and region
rng=np.random.default_rng(7); keep=[]; H['st']=H.province*10+H.region; P=H.groupby('pc').agg(st=('st','first')); ix={k:v.index.to_numpy() for k,v in H.reset_index().groupby('pc')}; Z=H.reset_index()
arr=Z[['pw']].to_numpy()[:,0]; isS=(Z.grp=='seller').to_numpy(); isB=(Z.grp=='buyer').to_numpy(); ru=(Z.region==1).to_numpy(); fa=Z.farmer.to_numpy(); q1=(Z.q==1).to_numpy()
for _ in range(300):
    i=np.concatenate([ix[p] for st,d in P.groupby('st') for p in rng.choice(d.index.to_numpy(),len(d))]); A=arr[i]; f_=lambda m,c: 100*A[m[i]&c[i]].sum()/A[c[i]].sum(); al=np.ones(len(arr),bool); keep.append([f_(isS,al),f_(isB,al),f_(isS,ru),f_(isB,ru),f_(isS,fa),f_(isB,fa),f_(isS,q1)])
o['ci95']={k:[round(v,1) for v in np.percentile(np.array(keep)[:,j],[2.5,97.5])] for j,k in enumerate(['seller_all','buyer_all','seller_rural','buyer_rural','seller_farmers','buyer_farmers','seller_poorest'])}
for sd in (0,.08): 
    n=np.where(H.kept>0,(H.kept*(1-sd)-H.own).clip(lower=0),0)-H.buy; o[f'seed{sd}']=round(100*H.pw[n>10].sum()/H.pw.sum(),1)
print('JSON',json.dumps(o,default=float))
