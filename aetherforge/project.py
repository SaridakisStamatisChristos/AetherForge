"""Multi-file Python project synthesis using external black-box acceptance cases."""
from dataclasses import dataclass
import ast
import hashlib
import json
from pathlib import PurePosixPath,Path
import re
import tempfile

@dataclass(frozen=True)
class IOCase:
    stdin: str
    stdout: str

@dataclass(frozen=True)
class ProjectSpec:
    goal: str
    examples: tuple[IOCase,...]
    holdout: tuple[IOCase,...]
    @classmethod
    def load(cls,d):
        if not isinstance(d,dict) or set(d)!={"goal","examples","holdout"}:
            raise ValueError("project fields: goal, examples, holdout")
        if not isinstance(d["goal"],str) or not 1<=len(d["goal"].strip())<=8000:
            raise ValueError("invalid project goal")
        seen=set()
        def cases(rows):
            if not isinstance(rows,list) or not 1<=len(rows)<=20:
                raise ValueError("need 1..20 cases per partition")
            out=[]
            for row in rows:
                if not isinstance(row,dict) or set(row)!={"stdin","stdout"}:
                    raise ValueError("invalid case")
                a,b=row["stdin"],row["stdout"]
                if not isinstance(a,str) or not isinstance(b,str) or max(len(a.encode()),len(b.encode()))>16384 or a in seen:
                    raise ValueError("invalid or duplicate I/O case")
                seen.add(a); out.append(IOCase(a,b))
            return tuple(out)
        return cls(d["goal"],cases(d["examples"]),cases(d["holdout"]))

def validate_files(raw):
    if not isinstance(raw,dict) or not 1<=len(raw)<=30 or "main.py" not in raw:
        raise ValueError("need main.py and at most 30 Python files")
    total=0
    for path,source in raw.items():
        if not isinstance(path,str) or not isinstance(source,str) or len(path)>180:
            raise ValueError("invalid file")
        parts=path.split("/")
        if any(not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*",p) for p in parts[:-1]) or not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*\.py",parts[-1]):
            raise ValueError("only relative Python module paths allowed")
        if PurePosixPath(path).is_absolute() or path.startswith("/") or "\\" in path:
            raise ValueError("unsafe path")
        total+=len(source.encode())
        if total>200_000: raise ValueError("project source too large")
        ast.parse(source,filename=path)
    for p in raw:
        if any(other.startswith(p+"/") for other in raw):
            raise ValueError("file/directory collision")
    if len({p.lower() for p in raw})!=len(raw): raise ValueError("case-insensitive collision")
    return dict(sorted(raw.items()))

def write_files(root,files):
    for path,source in validate_files(files).items():
        target=Path(root)/path
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("x",encoding="utf-8",newline="\n") as f: f.write(source)

def evaluate(files,cases,runner):
    with tempfile.TemporaryDirectory(prefix="forge-project-") as directory:
        root=Path(directory).resolve()
        write_files(root,files)
        root.chmod(0o755)
        for p in root.rglob('*'):
            p.chmod(0o755 if p.is_dir() else 0o644)
        outcomes=[]
        for i,c in enumerate(cases):
            result=runner.run(root,c.stdin)
            actual=result.get("stdout","")
            outcomes.append({"case":i,"pass":result.get("status")=="ok" and actual==c.stdout,"expected":c.stdout,"actual":actual,"execution":result.get("status"),"stderr":result.get("stderr","")})
        return outcomes

def forge_project(spec,provider,runner,rounds=3,candidates=1):
    if type(rounds) is not int or not 1<=rounds<=5: raise ValueError("rounds must be 1..5")
    if type(candidates) is not int or not 1<=candidates<=4: raise ValueError("candidates must be 1..4")
    events=[{"glyph":"𝔓","goal":spec.goal,"training_cases":len(spec.examples)},{"glyph":"𝔖","interface":"Python stdlib, stdin/stdout"},{"glyph":"ℜ","pattern":"black-box CLI contract"}]
    feedback=[]
    previous=None
    seen=set()
    for i in range(rounds):
        viable=[]
        for j in range(candidates):
            prompt=json.dumps({"task":"Implement a Python 3 standard-library CLI with main.py entry point. Return {files: {relative_python_path: source}} only. Read stdin, write exact stdout. No dependencies or network. Repair using training feedback. Explore distinct implementations.","goal":spec.goal,"examples":[{"stdin":c.stdin,"stdout":c.stdout} for c in spec.examples],"previous":previous,"feedback":feedback,"candidate_index":j})
            try:
                candidate=validate_files(provider.generate(prompt)["files"])
            except (ValueError,TypeError,KeyError,SyntaxError,RecursionError,OSError) as exc:
                feedback=[{"error":type(exc).__name__}]
                events.append({"glyph":"𝔠","iteration":i+1,"candidate":j+1,"error":type(exc).__name__})
                continue
            hashes={p:hashlib.sha256(s.encode()).hexdigest() for p,s in candidate.items()}
            key=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
            if key in seen:
                events.append({"glyph":"𝔠","iteration":i+1,"candidate":j+1,"duplicate":True})
                continue
            seen.add(key)
            previous=candidate
            nodes=sum(sum(1 for _ in ast.walk(ast.parse(s))) for s in candidate.values())
            size=sum(len(s.encode()) for s in candidate.values())
            events.append({"glyph":"𝔠","iteration":i+1,"candidate":j+1,"files":hashes,"ast_nodes":nodes,"source_bytes":size})
            training=evaluate(candidate,spec.examples,runner)
            events.append({"glyph":"𝔳","candidate":key,"training":training})
            if any(x["execution"] in {"unavailable","cleanup_error"} for x in training):
                return {"accepted":False,"reason":"isolated runner unavailable or cleanup failed","events":events}
            if all(x["pass"] for x in training):
                viable.append(((nodes,size,key),candidate,hashes))
                feedback=[{"status":"training passed; seek simpler distinct implementation"}]
            else:
                feedback=training
                # Permit a later retry of identical source after transient runtime failure.
                if any(x["execution"] in {"timeout","error"} for x in training): seen.discard(key)
        if not viable:
            events.append({"glyph":"♻","decision":"repair"})
            continue
        rank,candidate,hashes=min(viable,key=lambda x:x[0])
        events.append({"glyph":"𝔊","selection":"minimum AST nodes then source bytes then hash","viable_candidates":len(viable),"selected":rank[2],"ast_nodes":rank[0],"source_bytes":rank[1]})
        holdout=evaluate(candidate,spec.holdout,runner)
        accepted=all(x["pass"] for x in holdout)
        events.append({"glyph":"𝔳","holdout":holdout})
        events.append({"glyph":"𝔊","training_accuracy":1.0,"holdout_accuracy":sum(x["pass"] for x in holdout)/len(holdout),"novelty":None})
        events.append({"glyph":"♻","decision":"accept" if accepted else "reject"})
        return {"accepted":accepted,"reason":"all supplied black-box cases passed" if accepted else "holdout failed","events":events,"files":candidate if accepted else {},"hashes":hashes}
    return {"accepted":False,"reason":"no training fit","events":events}

def export_project(out,spec,report):
    root=Path(out)
    root.mkdir(parents=True,exist_ok=False)
    (root/"evidence.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    if report["accepted"]:
        source=root/"source"; source.mkdir()
        write_files(source,report["files"])
        (root/"acceptance.json").write_text(json.dumps({"goal":spec.goal,"examples":[{"stdin":x.stdin,"stdout":x.stdout} for x in spec.examples],"holdout":[{"stdin":x.stdin,"stdout":x.stdout} for x in spec.holdout]},indent=2),encoding="utf-8")
        (root/"README.md").write_text("# Generated Python project\n\nRun only inside an isolated environment. Entry point: source/main.py. acceptance.json contains external black-box cases. Finite test agreement is not a security guarantee.\n",encoding="utf-8")
