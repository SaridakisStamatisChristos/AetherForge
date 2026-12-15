"""Explicit semantic graph, deterministic retrieval and validated local memory."""
import json
import re
import sqlite3
from pathlib import Path
from .ir import parse_expr

PATTERNS = {
 "arithmetic": ("sum add total difference product multiply square linear", ("add","sub","mul"), "combine integer operands"),
 "distance": ("distance absolute magnitude deviation", ("abs","sub"), "absolute difference"),
 "bounds": ("clamp bound minimum maximum limit cap", ("min","max"), "composition of order operations"),
 "division": ("divide quotient remainder modulo parity", ("floordiv","mod"), "integer quotient and remainder"),
}
def retrieve(goal):
    words = set(re.findall(r"[a-z]+", goal.lower()))
    result = []
    for key,(tags,ops,analogy) in PATTERNS.items():
        overlap = len(words & set(tags.split()))
        if overlap:
            result.append({"node":key,"overlap":overlap,"operators":list(ops),"analogy":analogy})
    return sorted(result,key=lambda x:(-x["overlap"],x["node"]))

class Memory:
    def __init__(self,path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS motifs (variables TEXT, expression TEXT, goal TEXT, evidence TEXT, PRIMARY KEY(variables,expression,goal))")
    def recall(self,spec):
        with sqlite3.connect(self.path) as db:
            rows = db.execute("SELECT expression FROM motifs WHERE variables=? ORDER BY goal,expression LIMIT 100",(json.dumps(spec.variables),)).fetchall()
        result=[]
        for (code,) in rows:
            try: result.append(parse_expr(code,spec.variables))
            except (ValueError,SyntaxError,RecursionError): continue
        return result
    def retain(self,spec,expr,evidence):
        if evidence.get("accepted") is not True:
            raise ValueError("unaccepted evidence")
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT OR REPLACE INTO motifs VALUES(?,?,?,?)",(json.dumps(spec.variables),expr.code(),spec.goal,json.dumps(evidence,sort_keys=True)))
