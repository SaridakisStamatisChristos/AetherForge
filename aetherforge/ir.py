"""Typed, bounded integer-function IR. No eval or exec in the search engine."""
from dataclasses import dataclass
import ast
import keyword
import re
import operator

LIMIT = 10**12
OPS = {"add": operator.add, "sub": operator.sub, "mul": operator.mul,
       "min": min, "max": max, "floordiv": operator.floordiv, "mod": operator.mod}
SYMBOLS = {"+": "add", "-": "sub", "*": "mul", "//": "floordiv", "%": "mod"}
AST_OPS = {ast.Add: "add", ast.Sub: "sub", ast.Mult: "mul",
           ast.FloorDiv: "floordiv", ast.Mod: "mod"}

def integer(x):
    if type(x) is not int or abs(x) > LIMIT:
        raise ValueError("integer outside bounded domain")
    return x

def name(x):
    if not isinstance(x, str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,39}", x) or keyword.iskeyword(x) or x in {"min", "max", "abs"}:
        raise ValueError("invalid or reserved identifier")
    return x

@dataclass(frozen=True, slots=True)
class Expr:
    op: str
    args: tuple

    @property
    def size(self):
        return 1 + sum(a.size for a in self.args if isinstance(a, Expr))

    def run(self, env):
        if self.op == "lit":
            return integer(self.args[0])
        if self.op == "var":
            return integer(env[self.args[0]])
        v = tuple(a.run(env) for a in self.args)
        return integer(abs(v[0]) if self.op == "abs" else OPS[self.op](*v))

    def code(self):
        if self.op in {"lit", "var"}:
            return str(self.args[0])
        a = [x.code() for x in self.args]
        if self.op in {"min", "max", "abs"}:
            return self.op + "(" + ", ".join(a) + ")"
        sym = next(k for k, v in SYMBOLS.items() if v == self.op)
        return "(" + a[0] + " " + sym + " " + a[1] + ")"

    def glyph(self):
        if self.op == "lit":
            return {"𝕀": self.args[0]}
        if self.op == "var":
            return {"𝕍": self.args[0]}
        return {"𝔉": self.op, "args": [a.glyph() for a in self.args]}

def parse_expr(source, variables):
    if not isinstance(source, str) or len(source) > 2048:
        raise ValueError("expression too large")
    def visit(n, depth=0):
        if depth > 16:
            raise ValueError("expression too deep")
        go = lambda x: visit(x, depth+1)
        if isinstance(n, ast.Constant):
            return Expr("lit", (integer(n.value),))
        if isinstance(n, ast.Name) and n.id in variables:
            return Expr("var", (n.id,))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            if isinstance(n.operand, ast.Constant):
                return Expr("lit", (integer(-integer(n.operand.value)),))
            return Expr("sub", (Expr("lit", (0,)), go(n.operand)))
        if isinstance(n, ast.BinOp) and type(n.op) in AST_OPS:
            return Expr(AST_OPS[type(n.op)], (go(n.left), go(n.right)))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in {"min", "max", "abs"} and not n.keywords and len(n.args) == (1 if n.func.id == "abs" else 2):
            return Expr(n.func.id, tuple(go(x) for x in n.args))
        raise ValueError("unsupported expression")
    return visit(ast.parse(source, mode="eval").body)

@dataclass(frozen=True, slots=True)
class Case:
    inputs: tuple[int, ...]
    output: int

@dataclass(frozen=True, slots=True)
class Spec:
    goal: str
    function: str
    variables: tuple[str, ...]
    examples: tuple[Case, ...]
    holdout: tuple[Case, ...]

    @classmethod
    def load(cls, d):
        if not isinstance(d, dict) or set(d) != {"goal","function","variables","examples","holdout"}:
            raise ValueError("spec fields: goal,function,variables,examples,holdout")
        goal = d["goal"]
        if not isinstance(goal, str) or not 1 <= len(goal.strip()) <= 4000:
            raise ValueError("invalid goal")
        function = name(d["function"])
        if not isinstance(d["variables"], list):
            raise ValueError("variables must be a list")
        variables = tuple(map(name, d["variables"]))
        if not 1 <= len(variables) <= 4 or len(set(variables)) != len(variables) or function in variables:
            raise ValueError("invalid variables")
        seen = set()
        def cases(rows):
            if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
                raise ValueError("need 1..100 cases per partition")
            out = []
            for row in rows:
                if not isinstance(row, dict) or set(row) != {"inputs","output"} or not isinstance(row["inputs"], list):
                    raise ValueError("invalid case")
                v = tuple(map(integer,row["inputs"]))
                if len(v) != len(variables) or v in seen:
                    raise ValueError("duplicate or invalid case arity")
                seen.add(v)
                out.append(Case(v, integer(row["output"])))
            return tuple(out)
        return cls(goal, function, variables, cases(d["examples"]), cases(d["holdout"]))


def emit_python(spec,expr):
    """Emit the same bounded intermediate semantics as the trusted IR."""
    def emit(e):
        if e.op in {"var","lit"}:
            body=str(e.args[0])
        else:
            args=[emit(a) for a in e.args]
            if e.op in {"min","max","abs"}:
                body="_b."+e.op+"("+", ".join(args)+")"
            else:
                sym=next(k for k,v in SYMBOLS.items() if v==e.op)
                body="("+args[0]+" "+sym+" "+args[1]+")"
        return "_checked("+body+")"
    return ("import builtins as _b\n\ndef _checked(x):\n"
            "    if _b.type(x) is not _b.int or _b.abs(x) > 1000000000000:\n"
            "        raise _b.ValueError('integer outside bounded domain')\n"
            "    return x\n\ndef "+spec.function+"("+", ".join(spec.variables)+"):\n"
            +"".join("    _checked("+v+")\n" for v in spec.variables)
            +"    return "+emit(expr)+"\n")
