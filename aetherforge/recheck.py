"""Independently recheck an exported advanced bundle; do not trust claimed proof fields."""
import argparse
import hashlib
import json
from pathlib import Path
from .typed import Contract
from .proof import prove
from .emit import emit,EXT

def verify(root):
    root=Path(root)
    c=Contract.load(json.loads((root/"contract.json").read_text(encoding="utf-8")))
    r=json.loads((root/"evidence.json").read_text(encoding="utf-8"))
    n=c.candidate(r["candidate"])
    p=prove(c,n)
    artifacts=r.get("artifacts",{})
    allowed={"target."+ext:lang for lang,ext in EXT.items()}
    if not isinstance(artifacts,dict) or not artifacts or not set(artifacts)<=set(allowed):raise ValueError("invalid artifact manifest")
    checked={}
    for name,digest in artifacts.items():
        data=(root/name).read_bytes()
        expected=emit(c,n,allowed[name]).encode("utf-8")
        checked[name]=data==expected and hashlib.sha256(data).hexdigest()==digest
    return {"verified":p["status"]=="equivalent" and all(checked.values()),"proof":p,"artifacts":checked}
def main(argv=None):
    parser=argparse.ArgumentParser();parser.add_argument("root",type=Path);a=parser.parse_args(argv)
    result=verify(a.root);print(json.dumps(result,indent=2));return 0 if result["verified"] else 1
if __name__=="__main__":raise SystemExit(main())
