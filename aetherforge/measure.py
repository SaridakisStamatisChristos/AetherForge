"""Paired, reproducible benchmark for trusted IR-emitted Python functions."""
import random
import statistics
import time
import platform
from .typed import evaluate
from .emit import emit
from .proof import prove

def benchmark(c,n,seed=0,samples=256,repeats=7):
    if type(samples) is not int or not 1<=samples<=10000 or type(repeats) is not int or not 3<=repeats<=31: raise ValueError("invalid benchmark bounds")
    n=c.candidate(n.data())
    evidence=prove(c,n)
    if evidence["status"]!="equivalent": raise ValueError("benchmark requires equivalence evidence")
    rng=random.Random(seed)
    values=[tuple(int(rng.choice((False,True))) if s=="bool" else rng.randrange(1<<c.width) for _,s in c.variables) for _ in range(samples)]
    functions=[]
    for node in (c.reference,n):
        ns={}
        exec(compile(emit(c,node,"python"),"<trusted IR>","exec"),ns)
        functions.append(ns["target"])
    for args in values:
        env={k:bool(v) if s=="bool" else v for (k,s),v in zip(c.variables,args)}
        expected=int(evaluate(c.reference,env,c.width))
        if any(f(*args)!=expected for f in functions): raise ValueError("emitter mismatch")
    timings=[[],[]]
    for f in functions:
        for args in values:f(*args)
    for i in range(repeats):
        order=(0,1) if i%2==0 else (1,0)
        for k in order:
            start=time.perf_counter_ns()
            checksum=0
            for args in values:checksum^=functions[k](*args)
            elapsed=time.perf_counter_ns()-start
            timings[k].append(elapsed)
    return {"seed":seed,"samples":samples,"repeats":repeats,"python":platform.python_version(),"machine":platform.machine(),"platform":platform.platform(),"reference_ns":timings[0],"candidate_ns":timings[1],"reference_median_ns":statistics.median(timings[0]),"candidate_median_ns":statistics.median(timings[1]),"proof":evidence,"interpretation":"observed paired timings; no performance superiority claim"}
