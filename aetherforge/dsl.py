"""Parse a small textual contract language without evaluating source."""
import ast
from .typed import Node,Contract,width_check
BINARY={ast.Add:"add",ast.Sub:"sub",ast.Mult:"mul",ast.BitAnd:"and",ast.BitOr:"or",ast.BitXor:"xor",ast.LShift:"shl",ast.RShift:"shr"}
COMPARISONS={ast.Eq:"eq",ast.Lt:"ult",ast.LtE:"ule"}
def compile_contract(width,variables,expression):
    width_check(width)
    if not isinstance(variables,dict) or not isinstance(expression,str) or len(expression)>4096:raise ValueError("invalid textual contract")
    def visit(n,depth=0):
        if depth>20:raise ValueError("expression too deep")
        go=lambda t:visit(t,depth+1)
        if isinstance(n,ast.Constant):
            if type(n.value) is bool:return Node("const","bool",atom=n.value)
            if type(n.value) is int:return Node("const","bv",atom=n.value)
        if isinstance(n,ast.Name) and n.id in variables:return Node("var",variables[n.id],atom=n.id)
        if isinstance(n,ast.BinOp) and type(n.op) in BINARY:return Node(BINARY[type(n.op)],"bv",(go(n.left),go(n.right)))
        if isinstance(n,ast.UnaryOp):
            if isinstance(n.op,ast.Invert):return Node("not","bv",(go(n.operand),))
            if isinstance(n.op,ast.Not):return Node("lnot","bool",(go(n.operand),))
        if isinstance(n,ast.Compare) and len(n.ops)==1 and type(n.ops[0]) in COMPARISONS:return Node(COMPARISONS[type(n.ops[0])],"bool",(go(n.left),go(n.comparators[0])))
        if isinstance(n,ast.BoolOp) and len(n.values)==2:
            return Node("land" if isinstance(n.op,ast.And) else "lor","bool",tuple(go(x) for x in n.values))
        if isinstance(n,ast.IfExp):
            yes,no=go(n.body),go(n.orelse)
            return Node("ite",yes.sort,(go(n.test),yes,no))
        raise ValueError("unsupported contract syntax")
    node=visit(ast.parse(expression,mode="eval").body)
    return Contract(width,tuple(variables.items()),node.sort,node)

def propose_contract(goal,provider):
    """Model output is a proposal, not an accepted specification."""
    import json
    if not isinstance(goal,str) or not 1<=len(goal.strip())<=4000:raise ValueError("invalid goal")
    raw=provider.generate(json.dumps({"task":"Propose a fixed-width total bitvector/Boolean contract. Return {width:int,variables:{name:'bv'|'bool'},expression:string}. Expression may use integer literals, +,-,*,&,|,^,<<,>>,~,not,and,or,==,<,<=,Python conditional expressions. No calls. Width 1..30. User must review the proposed specification.","goal":goal}))
    if not isinstance(raw,dict) or set(raw)!={"width","variables","expression"}:raise ValueError("invalid provider contract")
    c=compile_contract(raw["width"],raw["variables"],raw["expression"])
    return {"goal":goal,"status":"proposed_requires_review","contract":c.data(),"expression":raw["expression"]}

def main(argv=None):
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description="Compile an explicit textual bitvector contract")
    p.add_argument("--width",type=int,required=True);p.add_argument("--variables",required=True,help="JSON object mapping names to bv or bool")
    p.add_argument("--expression",required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    c=compile_contract(a.width,json.loads(a.variables),a.expression)
    with a.out.open("x",encoding="utf-8") as f:json.dump(c.data(),f,indent=2)
    return 0
if __name__=="__main__":raise SystemExit(main())
