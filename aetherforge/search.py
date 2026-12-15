"""Budgeted bottom-up synthesis with deterministic ordering and evidence gates."""
from dataclasses import dataclass
from .ir import Expr, OPS
from .knowledge import retrieve

def check(expr,spec,cases):
    outcomes=[]
    for c in cases:
        try:
            actual=expr.run(dict(zip(spec.variables,c.inputs)))
            outcomes.append({"inputs":list(c.inputs),"expected":c.output,"actual":actual,"pass":actual==c.output})
        except (ValueError,ArithmeticError,KeyError) as e:
            outcomes.append({"inputs":list(c.inputs),"expected":c.output,"error":type(e).__name__,"pass":False})
    return outcomes

@dataclass
class SearchResult:
    expression: Expr | None
    attempts: int
    matches: int
    reason: str

def synthesize(spec,budget=20000,max_size=7,seeds=(),excluded=()):
    if type(budget) is not int or not 1<=budget<=200000 or type(max_size) is not int or not 1<=max_size<=11:
        raise ValueError("invalid search bounds")
    banned=set(excluded)
    attempts=matches=0
    best=None
    seen=set()
    levels={}
    hints=retrieve(spec.goal)
    ops=list(dict.fromkeys([op for h in hints for op in h["operators"]]+list(OPS)))
    constants=sorted({-2,-1,0,1,2,3,10})
    def consider(e,store=True):
        nonlocal attempts,matches,best
        if attempts>=budget or e in seen or e.size>max_size:
            return
        seen.add(e); attempts+=1
        outcomes=check(e,spec,spec.examples)
        # Keep partially undefined expressions: they can be useful on other inputs,
        # but strict eager evaluation means they cannot fit all training cases.
        if any("error" in x for x in outcomes): return
        if store: levels.setdefault(e.size,[]).append(e)
        if all(x["pass"] for x in outcomes) and e.code() not in banned:
            matches+=1
            if best is None or (e.size,e.code()) < (best.size,best.code()): best=e
    for s in seeds: consider(s,False)
    for x in spec.variables: consider(Expr("var",(x,)))
    for n in constants: consider(Expr("lit",(n,)))
    for size in range(2,max_size+1):
        if attempts>=budget or (best is not None and best.size<size): break
        for a in levels.get(size-1,[]):
            consider(Expr("abs",(a,)))
            if attempts>=budget: break
        for left in range(1,size-1):
            if attempts>=budget: break
            right=size-left-1
            for a in levels.get(left,[]):
                if attempts>=budget: break
                for b in levels.get(right,[]):
                    if attempts>=budget: break
                    for op in ops:
                        if op in {"add","mul","min","max"} and a.code()>b.code(): continue
                        consider(Expr(op,(a,b)))
                        if attempts>=budget: break
    return SearchResult(best,attempts,matches,"fit" if best else "budget exhausted" if attempts>=budget else "grammar exhausted")
