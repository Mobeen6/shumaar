# Keep the old askdata.json (and its "built" date, which keys Munshi's answer cache) if nothing but the date changed.
import json, sys
new, old = sys.argv[1], sys.argv[2]
a = json.load(open(new)); 
try: b = json.load(open(old))
except Exception: b = {}
def norm(x):
    x = {k: v for k, v in x.items() if k != "built"}
    if isinstance(x.get("ind"), list): x["ind"] = sorted(x["ind"], key=lambda i: str(i.get("id")))
    return x
if norm(a) == norm(b):
    print("unchanged"); sys.exit(0)
open(old, "w").write(json.dumps(a, separators=(",", ":"))); print("updated", a["built"])
