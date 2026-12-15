"""Read-only repository comprehension and constrained patch proposals."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
from .project import validate_files, evaluate, ProjectSpec

def snapshot(root):
    root=Path(root).resolve()
    if not root.is_dir(): raise ValueError("repository root must be a directory")
    files={}
    import os
    for directory,dirs,names in os.walk(root,followlinks=False):
        base=Path(directory)
        dirs[:]=sorted(d for d in dirs if not d.startswith(".") and d not in {"venv","node_modules","__pycache__","build","dist"} and not (base/d).is_symlink())
        for name in sorted(names):
            p=base/name
            if p.suffix!=".py" or p.is_symlink() or not p.is_file(): continue
            if p.stat().st_size>200000 or len(files)>=30: raise ValueError("repository exceeds supported scope")
            files[p.relative_to(root).as_posix()]=p.read_text(encoding="utf-8")
    return validate_files(files)

def inspect(files):
    result={}
    for path,s in validate_files(files).items():
        tree=ast.parse(s)
        result[path]={"sha256":hashlib.sha256(s.encode()).hexdigest(),"functions":[x.name for x in ast.walk(tree) if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))],"classes":[x.name for x in ast.walk(tree) if isinstance(x,ast.ClassDef)],"imports":sorted({a.name for x in ast.walk(tree) if isinstance(x,ast.Import) for a in x.names}|{x.module or "" for x in ast.walk(tree) if isinstance(x,ast.ImportFrom)})}
    return result

def propose(root,spec,provider,runner,allowed,rounds=3):
    original=snapshot(root)
    if not isinstance(allowed,(list,tuple)) or not allowed or any(p not in original for p in allowed): raise ValueError("explicit existing-file allowlist required")
    if type(rounds) is not int or not 1<=rounds<=5: raise ValueError("rounds must be 1..5")
    index=inspect(original)
    feedback=[];history=[]
    editable={p:original[p] for p in allowed}
    for i in range(rounds):
        prompt=json.dumps({"task":"Return {files: {allowed_path: complete replacement Python source}}. Modify only allowed files. Preserve CLI interface.","goal":spec.goal,"index":index,"editable":editable,"examples":[{"stdin":x.stdin,"stdout":x.stdout} for x in spec.examples],"feedback":feedback})
        try:
            changes=provider.generate(prompt)["files"]
            if not isinstance(changes,dict) or not changes or not set(changes)<=set(allowed): raise ValueError("patch scope violation")
            candidate=validate_files(original|changes)
        except (ValueError,TypeError,KeyError,SyntaxError,RecursionError,OSError) as exc:
            history.append({"iteration":i+1,"error":type(exc).__name__});feedback=[{"error":type(exc).__name__}];continue
        training=evaluate(candidate,spec.examples,runner)
        history.append({"iteration":i+1,"training":training})
        if any(x["execution"] in {"unavailable","cleanup_error"} for x in training): break
        if not all(x["pass"] for x in training):
            feedback=training;editable={p:candidate[p] for p in allowed};continue
        held=evaluate(candidate,spec.holdout,runner)
        accepted=all(x["pass"] for x in held)
        history.append({"holdout":held})
        diff="".join("".join(difflib.unified_diff(original[p].splitlines(keepends=True),candidate[p].splitlines(keepends=True),fromfile="a/"+p,tofile="b/"+p)) for p in sorted(changes))
        return {"accepted":accepted,"history":history,"baseline":index,"patch":diff if accepted else "","files":changes if accepted else {}}
    return {"accepted":False,"history":history,"baseline":index,"patch":"","files":{}}

def main(argv=None):
    import argparse,os
    from .providers import JSONProvider
    from .runner import DockerRunner
    p=argparse.ArgumentParser(description="Propose an isolated, scoped repository patch; never modifies source")
    p.add_argument("root",type=Path);p.add_argument("spec",type=Path);p.add_argument("--allow",nargs="+",required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--provider",choices=["ollama","openai"],required=True);p.add_argument("--endpoint",required=True);p.add_argument("--model",required=True)
    a=p.parse_args(argv)
    if a.spec.stat().st_size>1000000:p.error("spec too large")
    spec=ProjectSpec.load(json.loads(a.spec.read_text(encoding="utf-8")))
    r=propose(a.root,spec,JSONProvider(a.endpoint,a.model,a.provider,os.environ.get("AETHERFORGE_API_KEY")),DockerRunner(),a.allow)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"evidence.json").write_text(json.dumps(r,indent=2),encoding="utf-8")
    if r["accepted"]: (a.out/"proposal.patch").write_text(r["patch"],encoding="utf-8")
    return 0 if r["accepted"] else 1
if __name__=="__main__": raise SystemExit(main())
