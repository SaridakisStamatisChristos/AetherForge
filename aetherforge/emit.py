"""Portable lowering from typed IR. Inputs must satisfy the contract."""
from .typed import Node
LANGUAGES=("python","c","cpp","rust","typescript","go","cuda","sql","wasm")
SYMBOL={"add":"+","sub":"-","mul":"*","and":"&","or":"|","xor":"^","eq":"==","ult":"<","ule":"<=","land":"&","lor":"|"}

def emit(c,node,language):
    n=c.candidate(node.data())
    if language not in LANGUAGES: raise ValueError("unsupported language")
    names={name:f"x{i}" for i,(name,_) in enumerate(c.variables)}
    args=list(names.values())
    w=c.width;m=(1<<w)-1
    if language=="wasm":
        def wat(t):
            value=wat_inner(t)
            if len(value)>200000: raise ValueError('emitted expression exceeds limit')
            return value
        def wat_inner(t):
            if t.op=="var": return "(local.get $"+names[t.atom]+")"
            if t.op=="const": return f"(i32.const {int(t.atom)})"
            a=[wat(x) for x in t.args]; op=t.op
            if op=="ite": return f"(if (result i32) {a[0]} (then {a[1]}) (else {a[2]}))"
            if op=="lnot": return f"(i32.eqz {a[0]})"
            if op=="not": return f"(i32.xor {a[0]} (i32.const {m}))"
            if op in {"shl","shr"}:
                shift="shl" if op=="shl" else "shr_u"
                body=f"(i32.and (i32.{shift} {a[0]} {a[1]}) (i32.const {m}))"
                return f"(if (result i32) (i32.lt_u {a[1]} (i32.const {w})) (then {body}) (else (i32.const 0)))"
            k={"land":"and","lor":"or","ult":"lt_u","ule":"le_u"}.get(op,op)
            body=f"(i32.{k} {a[0]} {a[1]})"
            return f"(i32.and {body} (i32.const {m}))" if op in {"add","sub","mul"} else body
        return "(module (func (export \"target\") "+" ".join(f"(param ${x} i32)" for x in args)+" (result i32) "+wat(n)+"))\n"
    def ex(t):
        value=ex_inner(t)
        if len(value)>200000: raise ValueError('emitted expression exceeds limit')
        return value
    def ex_inner(t):
        op=t.op
        if op=="var": return (":"+names[t.atom]) if language=="sql" else names[t.atom]
        if op=="const":
            value=str(int(t.atom))
            return {"typescript":value+"n","rust":value+"u64","c":value+"ULL","cpp":value+"ULL","cuda":value+"ULL","go":"literal("+value+")"}.get(language,value)
        a=[ex(x) for x in t.args]
        mask=str(m)+("n" if language=="typescript" else "")
        one="1n" if language=="typescript" else "1"
        zero="0n" if language=="typescript" else "0"
        ww=str(w)+("n" if language=="typescript" else "")
        def cond(test,yes,no):
            if language=="python": return f"({yes} if {test} else {no})"
            if language=="sql": return f"(CASE WHEN {test} THEN {yes} ELSE {no} END)"
            if language=="rust": return f"(if {test} {{ {yes} }} else {{ {no} }})"
            if language=="go": return f"choose({test}, {yes}, {no})"
            return f"({test} ? {yes} : {no})"
        if op=="ite": return cond(f"{a[0]} != {zero}",a[1],a[2])
        if op=="lnot": return cond(f"{a[0]} == {zero}",one,zero)
        if op=="not": return f"({mask} - {a[0]})"
        if op in {"shl","shr"}:
            body=f"(({a[0]} {'<<' if op=='shl' else '>>'} {a[1]}) & {mask})"
            return cond(f"{a[1]} < {ww}",body,zero)
        if op in {"eq","ult","ule"}: return cond(f"{a[0]} {SYMBOL[op]} {a[1]}",one,zero)
        if op=="xor" and language=="sql": return f"(({a[0]} | {a[1]}) - ({a[0]} & {a[1]}))"
        if op=="sub" and language=="rust": body=f"({a[0]}).wrapping_sub({a[1]})"
        else: body=f"({a[0]} {SYMBOL[op]} {a[1]})"
        return f"({body} & {mask})" if op in {"add","sub","mul"} else body
    body=ex(n)
    if language=="python": return "def target("+", ".join(args)+"):\n    return "+body+"\n"
    if language in {"c","cpp","cuda"}:
        prefix="__host__ __device__ " if language=="cuda" else ""
        return "#include <stdint.h>\n"+prefix+"uint64_t target("+", ".join("uint64_t "+x for x in args)+") { return "+body+"; }\n"
    if language=="rust": return "pub fn target("+", ".join(x+": u64" for x in args)+") -> u64 { "+body+" }\n"
    if language=="typescript": return "export function target("+", ".join(x+": bigint" for x in args)+"): bigint { return "+body+"; }\n"
    if language=="go": return "package main\nfunc literal(x uint64) uint64 { return x }\nfunc choose(b bool,a,c uint64) uint64 { if b { return a }; return c }\nfunc target("+", ".join(x+" uint64" for x in args)+") uint64 { return "+body+" }\n"
    return "SELECT "+body+" AS result;\n"

EXT={"python":"py","c":"c","cpp":"cpp","rust":"rs","typescript":"ts","go":"go","cuda":"cu","sql":"sql","wasm":"wat"}
