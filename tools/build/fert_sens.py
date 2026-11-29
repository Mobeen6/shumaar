# District TFR from MICS 6 birth histories and the quality screen at three strictness levels
import pyreadstat,numpy as np,pandas as pd,json,sys
B=sys.argv[1]; out=[]
for p,dv in [('Punjab','hh7'),('Sindh','HH7'),('Khyber_Pakhtunkhwa','HH7'),('Balochistan','HH7')]:
    wm,mw=pyreadstat.read_sav(B+f'm6_{p}/wm.sav',usecols=['HH1','HH2','LN','WM17','WDOI','WDOB','WB4','CEB','wmweight',dv])
    bh,_=pyreadstat.read_sav(B+f'm6_{p}/bh.sav',usecols=['HH1','HH2','LN','BH4C','BH4F'])
    lab=mw.variable_value_labels[dv]; wm=wm[wm.WM17==1].rename(columns={dv:'dist'})
    k=['HH1','HH2','LN']; bh=bh.merge(wm[k+['WDOI','WDOB','wmweight','dist']],on=k)
    for d,g in wm.groupby('dist'):
        w=g.wmweight.values; exp=np.zeros(7)
        for m in range(1,37):
            a=((g.WDOI.values-m-g.WDOB.values)//12-15)//5
            for j in range(7): exp[j]+=w[(a==j)].sum()/12
        b=bh[bh.dist==d]; ago=b.WDOI-b.BH4C; b=b.assign(a=((b.BH4C-b.WDOB)//12-15)//5)
        rec=b[(ago>=1)&(ago<=36)]
        births=np.array([rec.wmweight[rec.a==j].sum() for j in range(7)])
        tfr=5*np.nansum(births/np.where(exp>0,exp,np.nan))
        old=g[(g.WB4>=40)&(g.WB4<=49)]; ceb=np.average(old.CEB.fillna(0),weights=old.wmweight) if len(old) else np.nan
        imp=(b.BH4F!=1).mean()*100 if len(b) else np.nan
        out.append([p,lab.get(d,str(d)),round(tfr,2),round(ceb,2),round(imp,1),len(g)])
df=pd.DataFrame(out,columns=['prov','dist','tfr','ceb4049','imputed_pct','women'])
def screen(r,up,lo,ip): return (r.tfr>r.ceb4049+up)|(r.tfr<lo*r.ceb4049)|(r.imputed_pct>ip)
for nm,(up,lo,ip) in {'site (1.0, 0.5x, 30%)':(1.0,0.5,30),'looser (1.5, 0.4x, 40%)':(1.5,0.4,40),'stricter (0.5, 0.6x, 20%)':(0.5,0.6,20)}.items():
    x=df[screen(df,up,lo,ip)]; print(nm,len(x),list(x.dist))
df.to_csv(sys.argv[2],index=False)
