import glob,pandas as pd,subprocess,re
g=lambda n: pd.read_stata([f for f in glob.glob('m/x/**/*.dta',recursive=True) if f.endswith(n)][0],convert_categoricals=False)
b=g('sec_6a_consum_exp.dta'); 
for c in ['q1','v1','q2','v2','q3','v3','q4','v4']: b[c]=pd.to_numeric(b[c],errors='coerce')
x=b[b.itc.between(11100,11130)]
print(x.groupby(['itc','pp','unit'],dropna=False).agg(n=('v1','count'),q1=('q1','median'),v1=('v1','median'),n3=('v3','count'),q3=('q3','median'),v3=('v3','median'),n4=('q4','count'),n2=('q2','count')).to_string())
print(b[b.itc<11000].groupby(['itc','pp'],dropna=False).agg(n=('v1','count'),v1=('v1','median'),v3=('v3','median')).to_string())
print(b.pp.value_counts(dropna=False).to_string()); print(sorted(b.itc.unique())[:60], len(b.itc.unique())); print(sorted(b.itc.unique()//1000*1000 if 0 else set((b.itc//1000).tolist())))
a=g('sec_10a_agrisheet.dta'); w=a[a.code==121]; print(w.describe().to_string()); w=w.assign(p=w.s10c3/w.s10c2); print(w.groupby('s10c1').p.describe().to_string()); print(w.head(8).to_string())
wt=g('weight.dta'); print(wt.weight.describe()); i=g('section_info.dta'); print(i.fstatus.value_counts(), i.groupby(['enum_year','enum_month']).size())
print(b.duplicated(['prcode','hhno','itc']).sum(), a.duplicated(['prcode','hhno','idc','occu_type','code']).sum())
for f in ['Male-Questionnaire-HIES-2024-25-English.pdf','Female-Questionnaire-HIES-2024-25-English.pdf']:
    t=subprocess.run(['pdftotext','-layout','m/'+f,'-'],capture_output=True,text=True).stdout
    L=t.splitlines()
    for k,l in enumerate(L):
        if re.search(r'(?i)wheat|fortnight|last month|SECTION\s*[- ]*6|reference period|atta|naan|bread',l): print(f[:6],k,re.sub(' +',' ',l)[:220])
    for k,l in enumerate(L):
        if re.search(r'(?i)section\s*10',l): print('\n'.join(re.sub(' {3,}','  ',z)[:200] for z in L[k:k+45])); break
