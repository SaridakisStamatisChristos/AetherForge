"""Portable, total, fixed-width bitvector/Boolean IR with explicit types."""
from dataclasses import dataclass
import json
import re
import hashlib

BV_BIN=frozenset(("add","sub","mul","and","or","xor","shl","shr"))
CMP=frozenset(("eq","ult","ule"))
BOOL_BIN=frozenset(("land","lor"))
OPS=BV_BIN|CMP|BOOL_BIN|{"not","lnot","ite","const","var"}
IDENT=re.compile(r"[a-z][a-z0-9_]{0,30}\Z")
# Emitters use positional names x0..x3 and a fixed entry point.
def width_check(width):
    if type(width) is not int or not 1<=width<=30: raise ValueError("width must be 1..30")
    return width

@dataclass(frozen=True,slots=True)
class Node:
    op:str
    sort:str
    args:tuple=()
    atom:int|str|bool|None=None
    @property
    def size(self): return 1+sum(a.size for a in self.args)
    def data(self):
        if self.op in {"const","var"}: return {"op":self.op,"sort":self.sort,"value":self.atom}
        return {"op":self.op,"sort":self.sort,"args":[a.data() for a in self.args]}
    def digest(self): return hashlib.sha256(json.dumps(self.data(),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def load_node(raw,variables,width,max_nodes=127):
    width_check(width)
    count=0
    def visit(d,depth):
        nonlocal count
        count+=1
        if count>max_nodes or depth>24: raise ValueError("IR complexity bound")
        if not isinstance(d,dict) or d.get("op") not in OPS or d.get("sort") not in {"bv","bool"}:
            raise ValueError("invalid typed node")
        op,s=d["op"],d["sort"]
        if op in {"const","var"}:
            if set(d)!={"op","sort","value"}: raise ValueError("invalid leaf")
            v=d["value"]
            if op=="var":
                if not isinstance(v,str) or variables.get(v)!=s: raise ValueError("unknown variable or sort")
            elif s=="bool":
                if type(v) is not bool: raise ValueError("Boolean literal required")
            elif type(v) is not int or not 0<=v<(1<<width): raise ValueError("bitvector literal out of range")
            return Node(op,s,atom=v)
        if set(d)!={"op","sort","args"} or not isinstance(d["args"],list): raise ValueError("invalid node arguments")
        a=tuple(visit(x,depth+1) for x in d["args"])
        sig=tuple(x.sort for x in a)
        valid=(op in BV_BIN and s=="bv" and sig==("bv","bv")) or (op in CMP and s=="bool" and sig==("bv","bv")) or (op in BOOL_BIN and s=="bool" and sig==("bool","bool")) or (op=="not" and s=="bv" and sig==("bv",)) or (op=="lnot" and s=="bool" and sig==("bool",)) or (op=="ite" and sig==("bool",s,s))
        if not valid: raise ValueError("type or arity mismatch")
        return Node(op,s,a)
    return visit(raw,0)

@dataclass(frozen=True,slots=True)
class Contract:
    width:int
    variables:tuple[tuple[str,str],...]
    result:str
    reference:Node
    def __post_init__(self):
        width_check(self.width)
        if not 1<=len(self.variables)<=4 or len(dict(self.variables))!=len(self.variables): raise ValueError("1..4 distinct variables required")
        if any(not isinstance(n,str) or not IDENT.fullmatch(n) or s not in {"bv","bool"} for n,s in self.variables): raise ValueError("invalid declaration")
        if self.result not in {"bv","bool"} or self.reference.sort!=self.result: raise ValueError("invalid result sort")
        load_node(self.reference.data(),dict(self.variables),self.width)
    @classmethod
    def load(cls,d):
        if not isinstance(d,dict) or set(d)!={"width","variables","result","reference"} or not isinstance(d["variables"],dict): raise ValueError("invalid contract")
        width=width_check(d["width"])
        variables=tuple(d["variables"].items())
        return cls(width,variables,d["result"],load_node(d["reference"],dict(variables),width))
    def data(self): return {"width":self.width,"variables":dict(self.variables),"result":self.result,"reference":self.reference.data()}
    def candidate(self,d):
        n=load_node(d,dict(self.variables),self.width)
        if n.sort!=self.result: raise ValueError("candidate result mismatch")
        return n

def evaluate(n,env,width):
    mask=(1<<width)-1
    if n.op=="const": return n.atom
    if n.op=="var": return env[n.atom]
    if n.op=="ite": return evaluate(n.args[1] if evaluate(n.args[0],env,width) else n.args[2],env,width)
    a=tuple(evaluate(x,env,width) for x in n.args)
    op=n.op
    if op=="not": return (~a[0])&mask
    if op=="lnot": return not a[0]
    x,y=a
    if op=="eq": return x==y
    if op=="ult": return x<y
    if op=="ule": return x<=y
    if op=="land": return x and y
    if op=="lor": return x or y
    if op=="shl": return (x<<y)&mask if y<width else 0
    if op=="shr": return x>>y if y<width else 0
    if op=="add": return (x+y)&mask
    if op=="sub": return (x-y)&mask
    if op=="mul": return (x*y)&mask
    if op=="and": return x&y
    if op=="or": return x|y
    if op=="xor": return x^y
    raise ValueError("unknown operation")

def run(contract,node,values):
    node=contract.candidate(node.data())
    if not isinstance(values,(list,tuple)) or len(values)!=len(contract.variables): raise ValueError("input arity")
    env={}
    for (n,s),v in zip(contract.variables,values):
        if s=="bool":
            if type(v) is not bool: raise ValueError("Boolean input required")
        elif type(v) is not int or not 0<=v<(1<<contract.width): raise ValueError("bitvector input out of range")
        env[n]=v
    return evaluate(node,env,contract.width)

def domain_size(c):
    return 1<<sum(c.width if s=="bv" else 1 for _,s in c.variables)

def domain(c,limit=65536):
    from itertools import product
    if domain_size(c)>limit: raise ValueError("domain exceeds exhaustive limit")
    return product(*(range(1<<c.width) if s=="bv" else (False,True) for _,s in c.variables))
