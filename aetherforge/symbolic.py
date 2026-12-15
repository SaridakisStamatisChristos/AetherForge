"""Exact semantic-signature enumerator for small finite typed domains."""
from itertools import product
from .typed import Node,domain,domain_size,evaluate,BV_BIN,CMP,BOOL_BIN
from .proof import exhaustive

def discover(c,budget=4000,max_size=5,domain_limit=256):
    if type(budget) is not int or not 1<=budget<=20000 or type(max_size) is not int or not 1<=max_size<=7 or type(domain_limit) is not int or not 1<=domain_limit<=256:
        raise ValueError("invalid symbolic bounds")
    if domain_size(c)>domain_limit:return {"status":"unknown","reason":"domain limit","attempts":0}
    envs=[dict(zip(dict(c.variables),v)) for v in domain(c,domain_limit)]
    target=tuple(evaluate(c.reference,e,c.width) for e in envs)
    signatures=set();levels={};attempts=0;found=None
    def add(n):
        nonlocal attempts,found
        if attempts>=budget or found is not None:return
        attempts+=1
        sig=tuple(evaluate(n,e,c.width) for e in envs)
        key=(n.sort,sig)
        if key in signatures:return
        signatures.add(key)
        levels.setdefault((n.size,n.sort),[]).append(n)
        if n.sort==c.result and sig==target:found=n
    for name,s in c.variables:add(Node("var",s,atom=name))
    for k in sorted({0,1,(1<<c.width)-1}):add(Node("const","bv",atom=k))
    for k in (False,True):add(Node("const","bool",atom=k))
    def stopped():return attempts>=budget or found is not None
    for size in range(2,max_size+1):
        if stopped():break
        for sort,op in (("bv","not"),("bool","lnot")):
            for a in levels.get((size-1,sort),[]):
                add(Node(op,sort,(a,)))
                if stopped():break
        for left in range(1,size-1):
            if stopped():break
            right=size-left-1
            for sort,ops in (("bv",sorted(BV_BIN|CMP)),("bool",sorted(BOOL_BIN))):
                if stopped():break
                for a in levels.get((left,sort),[]):
                    if stopped():break
                    for b in levels.get((right,sort),[]):
                        if stopped():break
                        for op in ops:
                            add(Node(op,"bool" if op in CMP or sort=="bool" else "bv",(a,b)))
                            if stopped():break
        for p in range(1,size-2):
            if stopped():break
            for q in range(1,size-p-1):
                if stopped():break
                r=size-p-q-1
                for sort in ("bv","bool"):
                    if stopped():break
                    for cond in levels.get((p,"bool"),[]):
                        if stopped():break
                        for a in levels.get((q,sort),[]):
                            if stopped():break
                            for b in levels.get((r,sort),[]):
                                add(Node("ite",sort,(cond,a,b)))
                                if stopped():break
    if found is None:return {"status":"unknown","reason":"budget" if attempts>=budget else "grammar exhausted","attempts":attempts,"signatures":len(signatures)}
    return {"status":"equivalent","attempts":attempts,"signatures":len(signatures),"candidate":found.data(),"proof":exhaustive(c,found,domain_limit)}
