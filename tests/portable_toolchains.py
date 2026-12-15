"""Compile emitted code and compare it to the independent IR interpreter."""
import json
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import tempfile
from aetherforge.typed import Node,Contract,evaluate
from aetherforge.emit import emit
from aetherforge.proof import smt

def node(op,s,*a): return Node(op,s,a)
def const(v): return Node("const","bv",atom=v)
def var(n): return Node("var","bv",atom=n)
def corpus():
    a,b=var("a"),var("b")
    for w in (3,30):
        eq=node("eq","bool",a,b); lt=node("ult","bool",a,b); le=node("ule","bool",a,b)
        expressions=[node(op,"bv",a,b) for op in ("add","sub","mul","and","or","xor","shl","shr")]+[node("not","bv",a),eq,lt,le,node("land","bool",lt,le),node("lor","bool",eq,lt),node("lnot","bool",eq),node("ite","bv",lt,a,b),node("sub","bv",const(0),const(1)),node("mul","bv",const((1<<w)-1),const((1<<w)-1))]
        values=[(x,y) for x in range(8) for y in range(8)] if w==3 else [(0,0),(0,1),(1,0),(1,29),(1,30),(1,31),(1,(1<<30)-1),((1<<30)-1,(1<<30)-1),(123456789,987654321)]
        for n in expressions:
            c=Contract(w,(("a","bv"),("b","bv")),n.sort,n)
            yield c,n,[(a,b,int(evaluate(n,{"a":a,"b":b},w))) for a,b in values]

def command(args,cwd):
    p=subprocess.run(args,cwd=cwd,capture_output=True,text=True,timeout=180)
    if p.returncode: raise RuntimeError(f"{args}: {p.stderr[-4000:]} {p.stdout[-1000:]}")
    return p.stdout

def qualify():
    data=list(corpus());count=sum(len(rows) for _,_,rows in data)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        # Native C/C++, Rust, Go and TypeScript: one compiled corpus per language.
        for lang in ("c","cpp","rust","go","typescript"):
            declarations=[];checks=[]
            for i,(c,n,rows) in enumerate(data):
                src=emit(c,n,lang)
                if lang in ("c","cpp"): src=src.replace("#include <stdint.h>\n","")
                if lang=="go": src=src[src.index("func target("):]
                declarations.append(re.sub(r"\btarget\b",f"target_{i}",src))
                for a,b,y in rows:
                    if lang in ("c","cpp"): checks.append(f"if(target_{i}({a}ULL,{b}ULL)!={y}ULL) return 1;")
                    elif lang=="rust": checks.append(f"assert_eq!(target_{i}({a},{b}),{y});")
                    elif lang=="go": checks.append(f"if target_{i}({a},{b})!={y} {{ panic(\"mismatch {i}\") }}")
                    else: checks.append(f"if(target_{i}({a}n,{b}n)!=={y}n) throw Error('mismatch {i}');")
            body="\n".join(declarations);test="\n".join(checks)
            if lang in ("c","cpp"):
                ext="c" if lang=="c" else "cpp"; compiler="gcc" if lang=="c" else "g++"
                (root/f"test.{ext}").write_text("#include <stdint.h>\n"+body+"\nint main(void){\n"+test+"\nreturn 0;\n}")
                command([compiler,"-O2",f"test.{ext}","-o","check"],root);command(["./check"],root)
            elif lang=="rust":
                (root/"test.rs").write_text(body+"\nfn main(){\n"+test+"\n}")
                command(["rustc","-O","test.rs","-o","check"],root);command(["./check"],root)
            elif lang=="go":
                helper="package main\nfunc literal(x uint64) uint64 { return x }\nfunc choose(b bool,a,c uint64) uint64 { if b {return a}; return c }\n"
                (root/"test.go").write_text(helper+body+"\nfunc main(){\n"+test+"\n}")
                command(["go","run","test.go"],root)
            else:
                (root/"test.ts").write_text(body+"\n"+test)
                tsc=str((Path.cwd()/"web/node_modules/.bin/tsc").resolve())
                command([tsc,"--target","ES2022","--module","commonjs","test.ts"],root);command(["node","test.js"],root)
            print(lang,count,"passed")
        # Python and SQLite, full same corpus.
        with sqlite3.connect(":memory:") as db:
            for c,n,rows in data:
                ns={};exec(emit(c,n,"python"),ns)
                for a,b,y in rows:
                    assert ns["target"](a,b)==y
                    assert db.execute(emit(c,n,"sql"),{"x0":a,"x1":b}).fetchone()[0]==y
        print("python/sql",count,"passed each")
        # WAT compilation followed by actual WebAssembly execution in Node.
        manifests=[]
        for i,(c,n,rows) in enumerate(data):
            (root/"test.wat").write_text(emit(c,n,"wasm"))
            command(["wat2wasm","test.wat","-o",f"test{i}.wasm"],root)
            manifests.append({"file":f"test{i}.wasm","rows":rows})
        (root/"manifest.json").write_text(json.dumps(manifests))
        (root/"check.cjs").write_text("const fs=require('fs'); (async()=>{for(const t of JSON.parse(fs.readFileSync('manifest.json'))){const {instance}=await WebAssembly.instantiate(fs.readFileSync(t.file));for(const [a,b,y] of t.rows){if(instance.exports.target(a,b)!==y)throw Error('wasm mismatch')}}})().catch(e=>{console.error(e);process.exit(1)})")
        command(["node","check.cjs"],root)
        print("wasm",count,"passed")
        # The CUDA emitter is additionally host-syntax checked with qualifiers
        # stripped; nvcc/device qualification is handled separately.
        src="#include <stdint.h>\n";tests=[]
        for i,(c,n,rows) in enumerate(data):
            s=emit(c,n,"cuda").replace("#include <stdint.h>\n","").replace("__host__ __device__ ","")
            src+=re.sub(r"\btarget\b",f"target_{i}",s)
            tests += [f"if(target_{i}({a}ULL,{b}ULL)!={y}ULL) return 1;" for a,b,y in rows]
        (root/"cuda_host.cpp").write_text(src+"int main(){\n"+"\n".join(tests)+"\nreturn 0;}")
        command(["g++","-O2","cuda_host.cpp","-o","check"],root);command(["./check"],root)
        print("cuda host semantics",count,"passed; device untested")
    a=var("a"); c=Contract(30,(("a","bv"),),"bv",node("add","bv",a,const(0)))
    assert smt(c,a)["status"]=="equivalent"
    assert smt(c,const(0))["status"]=="refuted"
    print("SMT equivalence and refutation passed")
if __name__=="__main__": qualify()
