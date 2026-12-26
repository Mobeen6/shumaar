# Keep the old askdata.json (and its "built" date, which keys Munshi's answer cache) if nothing but the date changed.
import json, sys
new, old = sys.argv[1], sys.argv[2]
a = json.load(open(new)); 
try: b = json.load(open(old))
except Exception: b = {}
if {k: v for k, v in a.items() if k != "built"} == {k: v for k, v in b.items() if k != "built"}:
    print("unchanged"); sys.exit(0)
open(old, "w").write(json.dumps(a, separators=(",", ":"))); print("updated", a["built"])
