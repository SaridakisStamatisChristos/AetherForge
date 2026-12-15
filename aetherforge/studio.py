"""General application synthesis: architecture, modular generation, repair, selection, acceptance."""
import hashlib
import json
from pathlib import Path
import sqlite3
import re
from .studio_contract import source_tree,safe_path,hashes,canonical,write_tree,ApplicationSpec
from .studio_profiles import PROFILES,load_profiles

def architecture(raw,profile):
    if not isinstance(raw,dict) or set(raw)!={"components","interfaces","files"}:raise ValueError("architecture requires components, interfaces, files")
    for field in ("components","interfaces"):
        v=raw[field]
        if not isinstance(v,list) or not 1<=len(v)<=40 or any(not isinstance(x,str) or not 1<=len(x.strip())<=1000 for x in v):raise ValueError("invalid architecture "+field)
    paths=raw["files"]
    if not isinstance(paths,list) or not 1<=len(paths)<=200 or len(set(paths))!=len(paths):raise ValueError("invalid planned files")
    source_tree({safe_path(x):"" for x in paths},profile.required)
    return {"components":raw["components"],"interfaces":raw["interfaces"],"files":paths}

def prompt(provider,payload):
    result=provider.generate(canonical(payload))
    if not isinstance(result,dict):raise ValueError("provider output must be JSON object")
    return result

def evaluate_cases(spec,source,cases,runner):
    outcomes=[]
    for case in cases:
        r=runner.run(spec.profile,source,case.input)
        match=r.get("status")=="ok" and canonical(r.get("actual"))==canonical(case.expected)
        outcomes.append({"label":case.label,"status":r.get("status"),"pass":match,"actual":r.get("actual"),"expected":case.expected,"stderr":r.get("stderr","")})
        if r.get("status") in {"unavailable","cleanup_error"}:break
    return outcomes

def complete(outcomes,cases):
    return len(outcomes)==len(cases) and all(x["pass"] for x in outcomes)

def fingerprint(source):
    return hashlib.sha256(canonical(hashes(source)).encode()).hexdigest()

def architecture_prompt(spec,profile):
    return {"phase":"architecture","task":"Plan a complete buildable application. Return {architecture:{components:[string],interfaces:[string],files:[relative text paths]}}. Define contracts, modules and data flow. Do not select execution commands or images.","contract":spec.public(),"runtime":profile.instructions,"required_files":profile.required}

def generate_source(spec,profile,plan,provider,batch_size=8):
    source={}
    paths=plan["files"]
    for i in range(0,len(paths),batch_size):
        batch=paths[i:i+batch_size]
        # Include already generated modules, subject to the same overall source bound.
        raw=prompt(provider,{"phase":"implementation","task":"Return {files:{path:complete file text}} for exactly requested paths. Implement the architecture and requirement contract. No placeholder code or fabricated tests. Runtime and build entrypoints are fixed by the operator.","contract":spec.public(),"runtime":profile.instructions,"architecture":plan,"requested_paths":batch,"existing_files":source})
        chunk=raw["files"]
        if not isinstance(chunk,dict) or set(chunk)!=set(batch):raise ValueError("module batch did not match planned paths")
        source=source_tree(source|chunk)
    return source_tree(source,profile.required)

def repair(spec,profile,plan,provider,source,feedback):
    raw=prompt(provider,{"phase":"repair","task":"Return {files:{existing path:complete replacement text}}. Fix observed training failures while preserving architecture and interfaces. Only replace existing files.","contract":spec.public(),"runtime":profile.instructions,"architecture":plan,"existing_files":source,"feedback":feedback})
    delta=raw["files"]
    if not isinstance(delta,dict) or not delta or not set(delta)<=source.keys():raise ValueError("repair scope violation")
    return source_tree(source|delta,profile.required)

class ApplicationMemory:
    """Optional local-only source motif store. New tasks must requalify recalled candidates."""
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS apps (id TEXT PRIMARY KEY, profile TEXT, goal TEXT, source TEXT, architecture TEXT, evidence_hash TEXT)")
    def retain(self,spec,source,plan,runner):
        # Evidence is independently regenerated before retention, not accepted from caller.
        training=evaluate_cases(spec,source,spec.training,runner)
        held=evaluate_cases(spec,source,spec.holdout,runner) if complete(training,spec.training) else []
        if not complete(training,spec.training) or not complete(held,spec.holdout):raise ValueError("memory qualification failed")
        key=fingerprint(source);evidence_hash=hashlib.sha256(canonical([training,held]).encode()).hexdigest()
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT OR REPLACE INTO apps VALUES(?,?,?,?,?,?)",(key,spec.profile,spec.goal,canonical(source),canonical(plan),evidence_hash))
        return key
    def recall(self,spec,profile,limit=2):
        words=set(re.findall(r"[a-z0-9]+",spec.goal.lower()))
        found=[]
        with sqlite3.connect(self.path) as db:
            rows=db.execute("SELECT id,goal,source,architecture FROM apps WHERE profile=? ORDER BY id LIMIT 100",(spec.profile,)).fetchall()
        for key,goal,raw,plan in rows:
            terms=set(re.findall(r"[a-z0-9]+",goal.lower()))
            overlap=len(terms&words)/max(1,len(terms|words))
            if overlap<=0:continue
            try:
                source=source_tree(json.loads(raw),profile.required);layout=architecture(json.loads(plan),profile)
                if set(layout["files"])!=source.keys() or fingerprint(source)!=key:continue
                found.append((overlap,key,source,layout))
            except (ValueError,TypeError,KeyError,RecursionError):continue
        return sorted(found,key=lambda x:(-x[0],x[1]))[:limit]

def synthesize_application(spec,providers,runner,rounds=3,candidates=2,memory=None,profiles=PROFILES):
    if type(rounds) is not int or not 1<=rounds<=5 or type(candidates) is not int or not 1<=candidates<=4:raise ValueError("campaign bounds")
    if not isinstance(providers,(list,tuple)) or not 1<=len(providers)<=4:raise ValueError("1..4 providers required")
    if len({label for label,_ in providers})!=len(providers):raise ValueError("duplicate provider labels")
    profile=profiles[spec.profile]
    events=[{"stage":"intent","profile":spec.profile,"requirements":list(spec.requirements)},{"stage":"semantic","runtime_contract":profile.instructions}]
    seen=set();viable=[]
    def assess(source,plan,label,iteration):
        key=fingerprint(source)
        if key in seen:return None,False
        seen.add(key)
        outcomes=evaluate_cases(spec,source,spec.training,runner)
        events.append({"stage":"verification","candidate":key,"provider":label,"iteration":iteration,"training":outcomes})
        if any(x["status"] in {"unavailable","cleanup_error"} for x in outcomes):raise RuntimeError("runtime unavailable or cleanup failed")
        if complete(outcomes,spec.training):
            rank=(sum(len(s.encode()) for s in source.values()),len(source),key)
            viable.append((rank,source,plan,label))
            return outcomes,True
        # A failed run may be transient; retry identical code only after runtime errors.
        if any(x["status"] in {"timeout","error"} for x in outcomes):seen.discard(key)
        return outcomes,False
    try:
        if memory:
            for score,key,source,plan in memory.recall(spec,profile):
                events.append({"stage":"analogy","motif":key,"similarity":score})
                assess(source,plan,"memory",0)
        for i in range(candidates):
            label,provider=providers[i%len(providers)]
            try:
                plan=architecture(prompt(provider,architecture_prompt(spec,profile))["architecture"],profile)
                events.append({"stage":"architecture","candidate":i+1,"provider":label,"plan":plan})
                source=generate_source(spec,profile,plan,provider)
                for iteration in range(1,rounds+1):
                    events.append({"stage":"generation","provider":label,"iteration":iteration,"hashes":hashes(source)})
                    feedback,passed=assess(source,plan,label,iteration)
                    if passed or feedback is None or iteration==rounds:break
                    events.append({"stage":"refinement","provider":label,"iteration":iteration})
                    source=repair(spec,profile,plan,provider,source,feedback)
            except (ValueError,TypeError,KeyError,SyntaxError,RecursionError,OSError) as exc:
                events.append({"stage":"rejected_proposal","provider":label,"error":type(exc).__name__,"detail":str(exc)[:500]})
        if not viable:return {"accepted":False,"reason":"no candidate passed training","events":events,"files":{}}
        rank,source,plan,label=min(viable,key=lambda x:x[0])
        events.append({"stage":"selection","candidate":rank[2],"provider":label,"training_qualified":len(viable),"source_bytes":rank[0],"file_count":rank[1],"metric":"minimum source bytes among training-qualified candidates; not a quality guarantee"})
        held=evaluate_cases(spec,source,spec.holdout,runner)
        accepted=complete(held,spec.holdout)
        events.append({"stage":"holdout","candidate":rank[2],"outcomes":held})
        result={"accepted":accepted,"reason":"all supplied acceptance cases passed" if accepted else "holdout failed","profile":spec.profile,"architecture":plan,"events":events,"files":source if accepted else {},"hashes":hashes(source) if accepted else {}}
        if accepted and memory:
            try:result["motif_id"]=memory.retain(spec,source,plan,runner)
            except (ValueError,RuntimeError,OSError,sqlite3.Error) as exc:result["memory_error"]=str(exc)
        return result
    except RuntimeError as exc:
        return {"accepted":False,"reason":str(exc),"events":events,"files":{}}

def export_application(out,spec,report):
    root=Path(out);root.mkdir(parents=True,exist_ok=False)
    (root/"evidence.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (root/"contract.json").write_text(json.dumps(spec.data(),indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    if report["accepted"]:
        if hashes(report["files"])!=report["hashes"]:raise ValueError("source/evidence mismatch")
        src=root/"source";src.mkdir();write_tree(src,report["files"])
        (root/"architecture.json").write_text(json.dumps(report["architecture"],indent=2)+"\n",encoding="utf-8")
        (root/"README.md").write_text("# Generated application\n\nProfile: "+spec.profile+"\n\nUse the selected trusted runtime profile. Review generated code before deployment. The evidence records supplied acceptance cases, not a general correctness or security proof.\n",encoding="utf-8")

def bundle_bytes(spec,report):
    """Build a portable accepted-source bundle without writing host files."""
    import io,zipfile
    if not report.get("accepted"):raise ValueError("cannot bundle rejected application")
    source=source_tree(report["files"])
    if hashes(source)!=report["hashes"]:raise ValueError("source/evidence mismatch")
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for path,content in source.items():z.writestr("source/"+path,content.encode())
        z.writestr("contract.json",canonical(spec.data()).encode())
        z.writestr("evidence.json",canonical(report).encode())
        z.writestr("architecture.json",canonical(report["architecture"]).encode())
    return out.getvalue()

def main(argv=None):
    import argparse,os
    from .providers import JSONProvider
    from .studio_runtime import ApplicationRunner
    p=argparse.ArgumentParser(description="General AetherForge application engineering")
    p.add_argument("contract",type=Path);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--provider",choices=["ollama","openai"]);p.add_argument("--endpoint");p.add_argument("--model")
    p.add_argument("--providers",type=Path,help="JSON list of named provider definitions")
    p.add_argument("--profiles",type=Path,help="trusted local profile catalog additions");p.add_argument("--rounds",type=int,default=3);p.add_argument("--candidates",type=int,default=2);p.add_argument("--memory",type=Path)
    a=p.parse_args(argv)
    if a.contract.stat().st_size>1000000:p.error("contract too large")
    profiles=load_profiles(a.profiles)
    spec=ApplicationSpec.load(json.loads(a.contract.read_text(encoding="utf-8")),profiles)
    if a.providers:
        if a.provider or a.endpoint or a.model:p.error("choose single provider or ensemble")
        raw=json.loads(a.providers.read_text(encoding="utf-8"))
        if not isinstance(raw,list) or not 1<=len(raw)<=4:p.error("invalid provider ensemble")
        providers=[(x["label"],JSONProvider(x["endpoint"],x["model"],x.get("kind","ollama"),os.environ.get(x.get("key_env","AETHERFORGE_API_KEY")))) for x in raw]
    else:
        if not a.provider or not a.endpoint or not a.model:p.error("provider, endpoint and model required")
        providers=[(a.model,JSONProvider(a.endpoint,a.model,a.provider,os.environ.get("AETHERFORGE_API_KEY")))]
    report=synthesize_application(spec,providers,ApplicationRunner(profiles),a.rounds,a.candidates,ApplicationMemory(a.memory) if a.memory else None,profiles)
    export_application(a.out,spec,report);print(report["reason"]);return 0 if report["accepted"] else 1
if __name__=="__main__":raise SystemExit(main())
