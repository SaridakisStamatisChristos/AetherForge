"""Exhaustive proofs on finite domains; optional external SMT equivalence checking."""
import hashlib
import shutil
import subprocess
from .typed import domain,domain_size,evaluate

def exhaustive(c,node,limit=65536):
    n=c.candidate(node.data())
    count=domain_size(c)
    if count>limit: return {"status":"unknown","method":"exhaustive","domain_size":count,"checked":0}
    for i,values in enumerate(domain(c,limit),1):
        env=dict(zip(dict(c.variables),values))
        expected=evaluate(c.reference,env,c.width)
        actual=evaluate(n,env,c.width)
        if actual!=expected:
            return {"status":"refuted","method":"exhaustive","checked":i,"witness":list(values),"expected":expected,"actual":actual}
    return {"status":"equivalent","method":"exhaustive","checked":count,"domain_size":count}

SMT={"add":"bvadd","sub":"bvsub","mul":"bvmul","and":"bvand","or":"bvor","xor":"bvxor","shl":"bvshl","shr":"bvlshr","not":"bvnot","eq":"=","ult":"bvult","ule":"bvule","land":"and","lor":"or","lnot":"not","ite":"ite"}
def smt_query(c,node):
    node=c.candidate(node.data())
    names={n:f"x{i}" for i,(n,_) in enumerate(c.variables)}
    def emit(n):
        if n.op=="var": return names[n.atom]
        if n.op=="const": return ("true" if n.atom else "false") if n.sort=="bool" else f"(_ bv{n.atom} {c.width})"
        return "("+SMT[n.op]+" "+" ".join(map(emit,n.args))+")"
    decl="\n".join(f"(declare-fun {names[n]} () "+("Bool" if s=="bool" else f"(_ BitVec {c.width})")+")" for n,s in c.variables)
    return "(set-logic QF_BV)\n"+decl+"\n(assert (not (= "+emit(c.reference)+" "+emit(node)+")))\n(check-sat)\n"
def smt(c,node,timeout=10):
    if type(timeout) is not int or not 1<=timeout<=60: raise ValueError("SMT timeout")
    query=smt_query(c,node)
    report={"method":"z3/QF_BV","query_sha256":hashlib.sha256(query.encode()).hexdigest(),"query":query,"status":"unknown"}
    executable=shutil.which("z3")
    if not executable: return dict(report,reason="z3 unavailable")
    try:
        version=subprocess.run([executable,"-version"],capture_output=True,text=True,timeout=5,check=True)
        p=subprocess.run([executable,"-in","-smt2"],input=query,capture_output=True,text=True,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired,subprocess.CalledProcessError) as e:
        return dict(report,reason=type(e).__name__)
    answer=p.stdout.strip()
    report.update({"solver":version.stdout.strip(),"answer":answer,"returncode":p.returncode})
    if p.returncode==0 and answer=="unsat": report["status"]="equivalent"
    if p.returncode==0 and answer=="sat": report["status"]="refuted"
    return report

def prove(c,node,limit=65536,use_smt=True):
    r=exhaustive(c,node,limit)
    return smt(c,node) if r["status"]=="unknown" and use_smt else r
