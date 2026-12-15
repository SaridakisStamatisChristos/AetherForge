"""Typed semantic graph with structural matching and evidence-backed motif retrieval."""
from dataclasses import dataclass
from collections import Counter
import json
import sqlite3
from pathlib import Path
from .typed import Contract,Node
from .evolution import paths
from .proof import prove

FAMILIES={"arithmetic":("add","sub","mul"),"bitwise":("and","or","xor","not"),"shift":("shl","shr"),"order":("eq","ult","ule"),"control":("ite","land","lor","lnot")}
def graph(node):
    nodes={};edges=[]
    for p,n in paths(node):
        k="root"+"".join("."+str(x) for x in p)
        nodes[k]={"op":n.op,"sort":n.sort,"atom":n.atom}
        if p: edges.append({"from":"root"+"".join("."+str(x) for x in p[:-1]),"to":k,"relation":"operand","position":p[-1]})
        for family,ops in FAMILIES.items():
            if n.op in ops:
                nodes["family:"+family]={"op":"family","sort":family}
                edges.append({"from":k,"to":"family:"+family,"relation":"instance_of"})
    return {"nodes":nodes,"edges":edges}

def features(node):
    return Counter((n.op,n.sort,len(n.args)) for _,n in paths(node))
def similarity(a,b):
    x,y=features(a),features(b)
    return sum((x&y).values())/sum((x|y).values())
def rename(node,mapping):
    if node.op=="var": return Node("var",node.sort,atom=mapping[node.atom])
    if not node.args:return node
    return Node(node.op,node.sort,tuple(rename(a,mapping) for a in node.args))

class SemanticStore:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS verified_motifs (id TEXT PRIMARY KEY, contract TEXT NOT NULL, candidate TEXT NOT NULL, proof TEXT NOT NULL)")
    def retain(self,c,node):
        n=c.candidate(node.data())
        p=prove(c,n)
        if p["status"]!="equivalent": raise ValueError("motif is not proven equivalent")
        import hashlib
        data=json.dumps(c.data(),sort_keys=False,separators=(",",":"))
        key=hashlib.sha256((data+n.digest()).encode()).hexdigest()
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT OR REPLACE INTO verified_motifs VALUES(?,?,?,?)",(key,data,json.dumps(n.data()),json.dumps(p)))
        return key
    def retrieve(self,c,limit=8):
        if type(limit) is not int or not 1<=limit<=32: raise ValueError("invalid retrieval limit")
        with sqlite3.connect(self.path) as db:
            rows=db.execute("SELECT id,contract,candidate FROM verified_motifs ORDER BY id LIMIT 1000").fetchall()
        found=[]
        for key,raw,cand in rows:
            try:
                old=Contract.load(json.loads(raw))
                if old.width!=c.width or old.result!=c.result or [s for _,s in old.variables]!=[s for _,s in c.variables]: continue
                mapping={a:b for (a,_),(b,_) in zip(old.variables,c.variables)}
                n=rename(old.candidate(json.loads(cand)),mapping)
                n=c.candidate(n.data())
                score=similarity(rename(old.reference,mapping),c.reference)
                found.append((score,key,n))
            except (ValueError,TypeError,KeyError,RecursionError): continue
        return sorted(found,key=lambda row:(-row[0],row[1]))[:limit]
