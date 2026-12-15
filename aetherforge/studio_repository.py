"""General source-tree repository comprehension and bounded patch proposals."""
import difflib
import json
import os
from pathlib import Path
import re
from .studio_contract import source_tree,safe_path,hashes,canonical
from .studio import evaluate_cases,complete,prompt
from .studio_profiles import PROFILES,load_profiles

IGNORED={"node_modules","target","dist","build","venv","__pycache__","vendor"}
def snapshot(root):
    root=Path(root).resolve()
    if not root.is_dir():raise ValueError("repository root must be a directory")
    files={};skipped=[]
    for directory,dirs,names in os.walk(root,followlinks=False):
        base=Path(directory)
        dirs[:]=sorted(d for d in dirs if not d.startswith(".") and d not in IGNORED and not (base/d).is_symlink())
        for name in sorted(names):
            p=base/name;relative=p.relative_to(root).as_posix()
            if name.startswith(".") or p.is_symlink() or not p.is_file():continue
            try:safe_path(relative)
            except ValueError:
                skipped.append(relative);continue
            if len(files)>=200 or p.stat().st_size>250000:raise ValueError("repository exceeds snapshot limits")
            files[relative]=p.read_text(encoding="utf-8")
    return source_tree(files),skipped

def index(source):
    result={}
    for path,s in source_tree(source).items():
        result[path]={"sha256":hashes({path:s})[path],"bytes":len(s.encode()),"declarations":re.findall(r"(?m)^\s*(?:export\s+|pub\s+)?(?:def|class|function|struct|interface|fn|func|type)\s+([A-Za-z_][A-Za-z0-9_]*)",s)[:100]}
    return result

def unified(old,new):
    result=[]
    for p in sorted(set(old)|set(new)):
        if old.get(p)==new.get(p) and p in old and p in new:continue
        a=old.get(p,"").splitlines(keepends=True);b=new.get(p,"").splitlines(keepends=True)
        for line in difflib.unified_diff(a,b,fromfile="a/"+p if p in old else "/dev/null",tofile="b/"+p if p in new else "/dev/null"):
            if not line.endswith("\n"):
                result.append(line+"\n\\ No newline at end of file\n")
            else:result.append(line)
    return "".join(result)

def propose_application_patch(root,spec,provider,runner,allowed,context=(),rounds=3,profiles=PROFILES):
    if type(rounds) is not int or not 1<=rounds<=5:raise ValueError("rounds must be 1..5")
    if not isinstance(allowed,(list,tuple)) or not allowed or len(allowed)>100:raise ValueError("explicit edit allowlist required")
    allow=set(map(safe_path,allowed));context=set(map(safe_path,context))
    original,skipped=snapshot(root);profile=profiles[spec.profile]
    source_tree(original,profile.required)
    if not context<=original.keys():raise ValueError("context path not in snapshot")
    baseline=index(original)
    old=evaluate_cases(spec,original,spec.training,runner)
    history=[{"stage":"baseline","training":old}]
    if any(x["status"] in {"unavailable","cleanup_error"} for x in old):return {"accepted":False,"reason":"runtime unavailable","history":history,"baseline":baseline}
    working=original.copy();feedback=old
    for i in range(rounds):
        try:
            raw=prompt(provider,{"phase":"repository-repair","task":"Return {files:{allowed path:complete replacement text or null to delete}}. Only edit explicitly allowed paths. Preserve public interfaces unless goal requires change. Do not select execution commands.","contract":spec.public(),"runtime":profile.instructions,"index":baseline,"allowed":sorted(allow),"editable":{p:working[p] for p in sorted(allow&working.keys())},"context":{p:working[p] for p in sorted(context&working.keys())},"feedback":feedback})
            delta=raw["files"]
            if not isinstance(delta,dict) or not delta or not set(delta)<=allow:raise ValueError("edit scope violation")
            candidate=working.copy()
            for p,s in delta.items():
                if s is None:
                    if p not in candidate:raise ValueError("cannot delete absent file")
                    del candidate[p]
                else:candidate[p]=s
            candidate=source_tree(candidate,profile.required)
            if candidate==original:raise ValueError("empty patch")
        except (ValueError,TypeError,KeyError,RecursionError,OSError) as exc:
            history.append({"iteration":i+1,"error":str(exc)[:500]});feedback=[{"error":str(exc)[:500]}];continue
        training=evaluate_cases(spec,candidate,spec.training,runner)
        history.append({"iteration":i+1,"training":training})
        if any(x["status"] in {"unavailable","cleanup_error"} for x in training):break
        if not complete(training,spec.training):
            working=candidate;feedback=training;continue
        held=evaluate_cases(spec,candidate,spec.holdout,runner)
        accepted=complete(held,spec.holdout);history.append({"stage":"holdout","outcomes":held})
        changes={p:candidate.get(p) for p in sorted(set(original)|set(candidate)) if original.get(p)!=candidate.get(p)}
        return {"accepted":accepted,"reason":"supplied cases passed" if accepted else "holdout failed","profile":spec.profile,"baseline":baseline,"skipped_paths":skipped,"history":history,"patch":unified(original,candidate) if accepted else "","files":changes if accepted else {},"candidate_hashes":hashes(candidate) if accepted else {}}
    return {"accepted":False,"reason":"no accepted patch","history":history,"baseline":baseline,"skipped_paths":skipped,"files":{},"patch":""}

def main(argv=None):
    import argparse
    from .studio_contract import ApplicationSpec
    from .studio_runtime import ApplicationRunner
    from .providers import JSONProvider
    p=argparse.ArgumentParser(description="Propose an application patch without modifying original repository")
    p.add_argument("root",type=Path);p.add_argument("contract",type=Path);p.add_argument("--allow",nargs="+",required=True);p.add_argument("--context",nargs="*",default=[]);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--profiles",type=Path);p.add_argument("--provider",choices=["ollama","openai"],required=True);p.add_argument("--endpoint",required=True);p.add_argument("--model",required=True)
    a=p.parse_args(argv)
    if a.contract.stat().st_size>1000000:p.error("contract too large")
    profiles=load_profiles(a.profiles)
    spec=ApplicationSpec.load(json.loads(a.contract.read_text(encoding="utf-8")),profiles)
    provider=JSONProvider(a.endpoint,a.model,a.provider,os.environ.get("AETHERFORGE_API_KEY"))
    report=propose_application_patch(a.root,spec,provider,ApplicationRunner(profiles),a.allow,a.context,profiles=profiles)
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/"evidence.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    if report["accepted"]:
        (a.out/"proposal.patch").write_text(report["patch"],encoding="utf-8")
        (a.out/"changes.json").write_text(json.dumps(report["files"],indent=2,ensure_ascii=False),encoding="utf-8")
    return 0 if report["accepted"] else 1
if __name__=="__main__":raise SystemExit(main())
