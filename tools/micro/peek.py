import glob,pandas as pd,sys
for f in sorted(glob.glob('m/x/**/*.dta',recursive=True)):
    try:
        r=pd.read_stata(f,iterator=True,convert_categoricals=False); L=r.variable_labels(); d=r.read(3)
        print('##',f.split('/')[-1],r._nobs if hasattr(r,'_nobs') else '', {k:(v or '')[:40] for k,v in list(L.items())[:26]}); print(d.iloc[:2,:14].to_string())
    except Exception as e: print(f,e)
