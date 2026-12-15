"""Application contracts and a strictly bounded, portable source-tree format."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import math

MAX_FILES=200
MAX_BYTES=1_000_000
SEG=re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}\Z")
EXTENSIONS={".py",".js",".mjs",".cjs",".ts",".tsx",".jsx",".html",".css",".json",".toml",".yaml",".yml",".md",".txt",".c",".h",".cpp",".hpp",".cc",".rs",".go",".mod",".sum",".sql",".java",".xml",".ini",".cfg",".lock",".svg",".sh",".wasm",".wat"}
RESERVED={"con","prn","aux","nul",*("com"+str(i) for i in range(1,10)),*("lpt"+str(i) for i in range(1,10))}
SPECIAL={"Makefile","CMakeLists.txt","Dockerfile","README","LICENSE","Cargo.lock","go.mod","go.sum"}
def safe_path(path):
    if not isinstance(path,str) or not 1<=len(path)<=240 or "\\" in path:raise ValueError("invalid source path")
    parts=path.split("/")
    if len(parts)>12 or any(not SEG.fullmatch(x) or x.endswith(".") or x.split(".")[0].lower() in RESERVED for x in parts):
        raise ValueError("unsafe source path: "+path)
    if any(x.lower() in {".git",".github","node_modules","__pycache__",".forge","forge_harness"} for x in parts):raise ValueError("reserved source path")
    if parts[-1] not in SPECIAL and Path(parts[-1]).suffix.lower() not in EXTENSIONS:raise ValueError("unsupported text file type")
    return path

def source_tree(raw,required=()):
    if not isinstance(raw,dict) or not 1<=len(raw)<=MAX_FILES:raise ValueError("source tree file count")
    result={};prefixes={};total=0
    for p,s in raw.items():
        p=safe_path(p)
        if not isinstance(s,str) or "\x00" in s:raise ValueError("source must be text without NUL")
        size=len(s.encode("utf-8"));total+=size
        if size>250000 or total>MAX_BYTES:raise ValueError("source size limit")
        parts=p.split("/")
        for i in range(1,len(parts)+1):
            prefix="/".join(parts[:i]);key=prefix.lower()
            if key in prefixes and prefixes[key]!=prefix:raise ValueError("case-insensitive path collision")
            prefixes[key]=prefix
        result[p]=s
    if any(any("/".join(p.split("/")[:i]) in result for i in range(1,len(p.split("/")))) for p in result):raise ValueError("file-directory collision")
    if not set(required)<=result.keys():raise ValueError("missing required files: "+str(sorted(set(required)-result.keys())))
    return dict(sorted(result.items()))

def write_tree(root,files,required=()):
    root=Path(root)
    if not root.is_dir() or root.is_symlink() or any(root.iterdir()):raise ValueError("need empty staging directory")
    for p,s in source_tree(files,required).items():
        target=root/p;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("x",encoding="utf-8",newline="\n") as f:f.write(s)
    root.chmod(0o755)
    for p in root.rglob("*"):p.chmod(0o755 if p.is_dir() else 0o644)

def hashes(files):
    return {p:hashlib.sha256(s.encode("utf-8")).hexdigest() for p,s in source_tree(files).items()}

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def json_value(value):
    def visit(x,depth=0):
        if depth>20:raise ValueError("JSON too deep")
        if x is None or type(x) in (bool,int,str):return
        if type(x) is float and math.isfinite(x):return
        if isinstance(x,list):
            for y in x:visit(y,depth+1)
        elif isinstance(x,dict) and all(isinstance(k,str) for k in x):
            for y in x.values():visit(y,depth+1)
        else:raise ValueError("invalid JSON value")
    visit(value)
    if len(canonical(value).encode())>32768:raise ValueError("case data too large")
    return value

@dataclass(frozen=True)
class ApplicationCase:
    label:str
    input:object
    expected:object

@dataclass(frozen=True)
class ApplicationSpec:
    goal:str
    profile:str
    requirements:tuple[str,...]
    training:tuple[ApplicationCase,...]
    holdout:tuple[ApplicationCase,...]
    @classmethod
    def load(cls,d,profiles):
        if not isinstance(d,dict) or set(d)!={"goal","profile","requirements","training","holdout"}:raise ValueError("application contract fields")
        goal=d["goal"];profile=d["profile"];requirements=d["requirements"]
        if not isinstance(goal,str) or not 1<=len(goal.strip())<=12000:raise ValueError("invalid goal")
        if not isinstance(profile,str) or profile not in profiles:raise ValueError("unknown runtime profile")
        if not isinstance(requirements,list) or not 1<=len(requirements)<=40 or any(not isinstance(x,str) or not 1<=len(x.strip())<=1000 for x in requirements):raise ValueError("invalid requirements")
        seen=set();labels=set()
        def cases(rows):
            if not isinstance(rows,list) or not 1<=len(rows)<=16:raise ValueError("need 1..16 cases per partition")
            out=[]
            for row in rows:
                if not isinstance(row,dict) or set(row)!={"label","input","expected"}:raise ValueError("invalid case")
                label=row["label"]
                if not isinstance(label,str) or not 1<=len(label)<=120 or label in labels:raise ValueError("duplicate or invalid label")
                inp=json_value(row["input"]);expected=json_value(row["expected"])
                key=canonical(inp)
                if key in seen:raise ValueError("duplicate case input across partitions")
                profiles[profile].validate_case(inp,expected)
                labels.add(label);seen.add(key);out.append(ApplicationCase(label,inp,expected))
            return tuple(out)
        return cls(goal,profile,tuple(requirements),cases(d["training"]),cases(d["holdout"]))
    def public(self):
        return {"goal":self.goal,"profile":self.profile,"requirements":list(self.requirements),"training":[{"label":x.label,"input":x.input,"expected":x.expected} for x in self.training]}
    def data(self):
        return self.public()|{"holdout":[{"label":x.label,"input":x.input,"expected":x.expected} for x in self.holdout]}
