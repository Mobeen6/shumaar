"""Update tracker.json series that come from SBP's own files (sbp.json). Other series are left as they are."""
import json
S=json.load(open('sbp.json'))['s']; T=json.load(open('tracker.json'))
MAP={'rem':'rem','ca':'ca','x':'x','m':'m','res':'res','usd':'usd'}
for k,sk in MAP.items():
    s={m:v for m,v in S[sk].items() if m>='2021-01' and v is not None}
    # keep provisional months entered by hand (e.g. end-month reserves from SBP's weekly release) until SBP's own file catches up
    last=max(s) if s else ''
    for m,v in zip(T[k]['m'],T[k]['v']):
        if m>last: s[m]=v
    T[k]['m']=sorted(s); T[k]['v']=[round(float(s[m]),3) for m in T[k]['m']]; T[k]['src']='SBP'
json.dump(T,open('tracker.json','w'),separators=(',',':'))
print({k:T[k]['m'][-1] for k in MAP})
