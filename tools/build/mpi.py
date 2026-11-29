# Pakistan national MPI 2019-20 (Planning Commission / UNDP / OPHI 2024 method) from PSLM 2019-20 microdata
import pandas as pd,numpy as np,json,sys
P=sys.argv[1]; OPT=json.loads(sys.argv[3]) if len(sys.argv)>3 else {}
rd=lambda f,**k: pd.read_stata(f'{P}/{f}.dta',convert_categoricals=False,**k)
w=rd('weight_file')[['psu','weights']]
pl=rd('plist',columns=['hhcode','idc','psu','province','region','district','age','sb1q4'])
c1=rd('secc1',columns=['hhcode','idc','sc1q01','sc1q02','sc1q05','sc1q10','sc1q14'])
f1=rd('secf1'); f2=rd('secf2'); h=rd('sech'); g=rd('secg'); ci=rd('seci'); sj=rd('secj')
per=pl.merge(c1,on=['hhcode','idc'],how='left')
HH=f1[['hhcode','psu','province','region','district']].merge(w,on='psu').set_index('hhcode')
size=per.groupby('hhcode').size(); HH['size']=size
D=pd.DataFrame(index=HH.index)
# education
grade=per.sc1q05.where(per.sc1q01==2,per.sc1q14.where(per.sc1q01==3)-1)   # completed grade
done5=(grade.between(5,24))
a10=per[per.age>10].assign(d5=done5[per.age>10])
if OPT.get('school')=='any': D['school']=~D.index.isin(a10[a10.d5].hhcode)
else:
    man=a10[(a10.sb1q4==1)&a10.d5].hhcode; wom=a10[(a10.sb1q4==2)&a10.d5].hhcode
    D['school']=~(D.index.isin(man)&D.index.isin(wom))
lo,hi=OPT.get('att',[6,11]); k=per[per.age.between(lo,hi)]
D['attend']=D.index.isin(k[k.sc1q01!=3].hhcode)
Q=[1,2,3,7,8]; k=per[per.age.between(4,16)&(per.sc1q01!=3)]
D['quality']=D.index.isin(k[k.sc1q02.isin(Q)|k.sc1q10.isin(Q)].hhcode)
# health
ch=ci.merge(pl[['hhcode','idc','age']],on=['hhcode','idc'],how='left'); ch=ch[ch.age<5]
got=lambda c: ch[c].isin([1,2,4])
need=got('siaq5a')&got('siaq5d')&got('siaq5k')&got('siaq5m')
if OPT.get('imm')=='lenient': bad=(ch.age>=1)&~need | (ch.siaq03==2)
else: bad=((ch.age>=1)&~need) | ((ch.age==0)&~got('siaq5a')) | (ch.siaq03==2)
D['imm']=D.index.isin(ch[bad].hhcode)
b=sj[sj.sjaq01.isin([1,2])]
D['anc']=D.index.isin(b[b.sjaq2a==2].hhcode)
UN=OPT.get('untrained',[1,3,9])
D['deliv']=D.index.isin(b[b.sjaq10.isin(UN)].hhcode)
# living standards
f2i=f2.set_index('hhcode'); f1i=f1.set_index('hhcode')
imp=f2i.sf2q01.isin([1,2,3,4,8,9,10,11,16]); far=f2i.sf2q04.isin([3,4,5])
D['water']=(~imp|far).reindex(D.index).fillna(True)
D['sanit']=(~f2i.sf2q11.isin([2,3,4,5,6])).reindex(D.index).fillna(True)
D['walls']=(~f1i.sf1q07.isin([1,5])).reindex(D.index).fillna(True)
D['crowd']=((HH['size']/f1i.sf1q04.where(f1i.sf1q04>0).reindex(D.index))>=4).fillna(False)
el=[1,2] if OPT.get('solar_elec') else [1]
D['elec']=(~f1i.sf1q10.isin(el)).reindex(D.index).fillna(True)
D['cook']=f1i.sf1q08.isin([1,6,7,8,9]).reindex(D.index).fillna(False)
own=h.assign(v=1).pivot_table(index='hhcode',columns='itc',values='v',aggfunc='max').reindex(D.index).fillna(0)
o=lambda *c: sum(own[x] if x in own else 0 for x in c).clip(upper=1)
phone=((f1i.sf1q11_1b==1)|(f1i.sf1q11_1c==1)).reindex(D.index).fillna(False).astype(int)
small=o(1)+o(2,3)+o(16)+o(10)+o(14)+o(20)+o(34)+o(9)+o(27)+phone
comp=((f1i.sf1q11_1d==1)|(f1i.sf1q11_1e==1)).reindex(D.index).fillna(False).astype(int)
large=o(4,5)+o(8)+o(33)+o(28)+comp
D['assets']=((small<=2)|(large==0))&(o(30)==0) if OPT.get('assets','or')=='or' else (small<=2)&(large==0)&(o(30)==0)
gi=g.set_index(['hhcode','itc'])
def val(itc,col='sgaq03'):
    s=g[(g.itc==itc)&(g.sgaq01==1)].groupby('hhcode')[col].sum(); return s.reindex(D.index).fillna(0)
land=g[(g.itc==1)&(g.sgaq01==1)]
irr=land[land.sgaq05==1].groupby('hhcode').sgaq03_con.sum().reindex(D.index).fillna(0); non=land[land.sgaq05!=1].groupby('hhcode').sgaq03_con.sum().reindex(D.index).fillna(0)
dland=(irr<1.125)&(non<2.25)
dlive=(val(4)<2)&(val(5)<3)&(val(7)<5)&(val(6)<1)
D['landlive']=(dland&dlive)&(HH.region==1)
W={'school':1/6,'attend':1/8,'quality':1/24,'imm':1/9,'anc':1/9,'deliv':1/9,'water':1/21,'sanit':1/21,'walls':1/42,'crowd':1/42,'elec':1/21,'cook':1/21,'assets':1/21,'landlive':1/21}
c=sum(D[k].astype(float)*v for k,v in W.items()); poor=c>=1/3-1e-9
HH['c']=c; HH['poor']=poor; pw=HH.weights*HH['size']
def agg(x):
    pw=x.weights*x['size']; H=np.average(x.poor,weights=pw); A=np.average(x.c[x.poor],weights=pw[x.poor]) if x.poor.any() else 0
    return pd.Series({'H':round(100*H,1),'A':round(100*A,1),'M':round(H*A,3),'n':len(x)})
out={'pak':agg(HH).to_dict(),'reg':HH.groupby('region').apply(agg).to_dict('index'),'prov':HH.groupby('province').apply(agg).to_dict('index'),
     'dist':HH.groupby('district').apply(agg).to_dict('index'),
     'uncens':{k:round(100*float(np.average(D[k],weights=pw)),1) for k in W}}
json.dump(out,open(sys.argv[2],'w'),default=float)
print('Pakistan',out['pak']); print('rural/urban',{k:v['H'] for k,v in out['reg'].items()}); print('prov (1KP 2Pb 3Sd 4Bl)',{k:v['H'] for k,v in out['prov'].items()})
print('uncensored %',out['uncens'])
