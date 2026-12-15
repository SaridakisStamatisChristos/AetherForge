"""Deterministic, typed mutation/recombination with proof-gated promotion."""
import random
from .typed import Node,evaluate,domain_size,domain
from .proof import prove

def paths(n,p=()):
    yield p,n
    for i,a in enumerate(n.args): yield from paths(a,p+(i,))

def replace(n,p,a):
    if not p: return a
    i,*tail=p
    args=list(n.args); args[i]=replace(args[i],tuple(tail),a)
    return Node(n.op,n.sort,tuple(args),n.atom)

def simplify(n,width):
    if not n.args: return n
    a=tuple(simplify(x,width) for x in n.args)
    n=Node(n.op,n.sort,a)
    if all(x.op=="const" for x in a): return Node("const",n.sort,atom=evaluate(n,{},width))
    if n.op=="ite" and a[1]==a[2]: return a[1]
    if n.op=="ite" and a[0].op=="const": return a[1] if a[0].atom else a[2]
    if n.op in {"not","lnot"} and a[0].op==n.op: return a[0].args[0]
    if n.op in {"add","sub","or","xor","shl","shr"} and a[1].op=="const" and a[1].atom==0: return a[0]
    if n.op=="mul" and a[1].op=="const" and a[1].atom==1: return a[0]
    if n.op in {"and","or"} and a[0]==a[1]: return a[0]
    if n.op in {"xor","sub"} and a[0]==a[1]: return Node("const","bv",atom=0)
    if n.op in {"eq","ule"} and a[0]==a[1]: return Node("const","bool",atom=True)
    return n

def evolve(c,generations=20,population=16,seed=0,proof_limit=65536,use_smt=True,seeds=()):
    if type(generations) is not int or not 1<=generations<=100 or type(population) is not int or not 2<=population<=64: raise ValueError("evolution bounds")
    if type(seed) is not int: raise ValueError("seed")
    rng=random.Random(seed)
    mask=(1<<c.width)-1
    # Training probes guide search; equivalence is a separate exhaustive/SMT gate.
    if domain_size(c)<=128: samples=list(domain(c,128))
    else: samples=[tuple(rng.choice((False,True)) if s=="bool" else rng.randrange(mask+1) for _,s in c.variables) for _ in range(128)]
    environments=[dict(zip(dict(c.variables),v)) for v in samples]
    oracle=[evaluate(c.reference,e,c.width) for e in environments]
    leaves=[Node("var",s,atom=n) for n,s in c.variables]+[Node("const","bv",atom=x) for x in sorted({0,1,mask})]+[Node("const","bool",atom=x) for x in (False,True)]
    cache={}
    def score(n):
        k=n.digest()
        if k not in cache: cache[k]=(sum(evaluate(n,e,c.width)!=v for e,v in zip(environments,oracle)),n.size,k)
        return cache[k]
    bank=[c.reference,simplify(c.reference,c.width)]
    for s in seeds:
        bank.append(c.candidate(s.data()))
    best=c.reference
    evidence={"status":"equivalent","method":"identity"}
    trace=[]
    checked=set()
    proof_budget=32
    for generation in range(generations):
        pool={n.digest():n for n in bank}
        for _ in range(population*3):
            a=rng.choice(bank)
            p,old=rng.choice(list(paths(a)))
            b=rng.choice(bank)
            donors=[n for _,n in paths(b) if n.sort==old.sort]+[n for n in leaves if n.sort==old.sort]
            if old.args and rng.random()<0.3:
                donors += [x for x in old.args if x.sort==old.sort]
            if not donors: continue
            new=simplify(replace(a,p,rng.choice(donors)),c.width)
            if new.size<=127:
                try: new=c.candidate(new.data())
                except ValueError: continue
                pool[new.digest()]=new
        bank=sorted(pool.values(),key=score)[:population]
        for n in bank:
            if score(n)[0] or n.size>=best.size or n.digest() in checked or len(checked)>=proof_budget: continue
            checked.add(n.digest())
            proof=prove(c,n,proof_limit,use_smt)
            trace.append({"generation":generation,"candidate":n.digest(),"nodes":n.size,"proof":proof})
            if proof["status"]=="equivalent": best,evidence=n,proof
    return {"candidate":best.data(),"reference_nodes":c.reference.size,"candidate_nodes":best.size,"proof":evidence,"evaluated":len(cache),"seed":seed,"trace":trace}
