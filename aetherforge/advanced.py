"""Advanced proof-gated synthesis CLI."""
import argparse
import json
from pathlib import Path
from .typed import Contract
from .evolution import evolve
from .emit import emit,LANGUAGES,EXT
from .semantic import SemanticStore,graph
from .proof import prove

def optimize(c,generations=20,population=16,seed=0,memory=None,providers=()):
    recalled=memory.retrieve(c) if memory else []
    seeds=[n for _,_,n in recalled]
    proposals=[]
    from .symbolic import discover
    symbolic=discover(c)
    if symbolic['status']=='equivalent':seeds.append(c.candidate(symbolic['candidate']))
    for label,p in providers:
        try:
            raw=p.generate(json.dumps({"task":"Return a typed equivalent IR as {candidate: node}. Preserve width, sorts and total semantics.","contract":c.data()}))
            n=c.candidate(raw["candidate"]); seeds.append(n); proposals.append({"provider":label,"candidate":n.digest()})
        except (ValueError,TypeError,KeyError,RecursionError,OSError) as exc: proposals.append({"provider":label,"error":type(exc).__name__})
    result=evolve(c,generations,population,seed,seeds=seeds)
    n=c.candidate(result["candidate"])
    result["symbolic"]=symbolic
    result["graph"]=graph(n); result["recalled"]=[{"score":s,"id":key} for s,key,_ in recalled];result["providers"]=proposals
    if memory and result["proof"]["status"]=="equivalent": result["motif_id"]=memory.retain(c,n)
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description="Proof-gated portable optimizer")
    p.add_argument("contract",type=Path);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--generations",type=int,default=20);p.add_argument("--population",type=int,default=16);p.add_argument("--seed",type=int,default=0)
    p.add_argument("--benchmark",action="store_true"); p.add_argument("--providers",type=Path); p.add_argument("--memory",type=Path);p.add_argument("--languages",nargs="+",choices=LANGUAGES,default=list(LANGUAGES))
    a=p.parse_args(argv)
    if a.contract.stat().st_size>100000: p.error("contract too large")
    c=Contract.load(json.loads(a.contract.read_text(encoding="utf-8")))
    providers=[]
    if a.providers:
        import os
        from .providers import JSONProvider
        config=json.loads(a.providers.read_text(encoding="utf-8"))
        if not isinstance(config,list) or not 1<=len(config)<=4: p.error("1..4 provider definitions required")
        for entry in config:
            providers.append((entry["label"],JSONProvider(entry["endpoint"],entry["model"],entry.get("kind","ollama"),os.environ.get(entry.get("key_env","AETHERFORGE_API_KEY")))))
    r=optimize(c,a.generations,a.population,a.seed,SemanticStore(a.memory) if a.memory else None,providers)
    a.out.mkdir(parents=True,exist_ok=False)
    n=c.candidate(r["candidate"])
    if a.benchmark:
        from .measure import benchmark
        r["benchmark"]=benchmark(c,n,seed=a.seed)
    import hashlib
    r["artifacts"]={}
    for lang in a.languages:
        name="target."+EXT[lang]; data=emit(c,n,lang).encode("utf-8")
        (a.out/name).write_bytes(data);r["artifacts"][name]=hashlib.sha256(data).hexdigest()
    (a.out/"evidence.json").write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf-8")
    (a.out/"contract.json").write_text(json.dumps(c.data(),indent=2),encoding="utf-8")
    print(json.dumps({"before":r["reference_nodes"],"after":r["candidate_nodes"],"proof":r["proof"]["status"]}))
    return 0
if __name__=="__main__": raise SystemExit(main())
