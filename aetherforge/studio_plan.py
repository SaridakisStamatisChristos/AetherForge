"""Natural-language intake. Model-proposed acceptance contracts are not user-approved truth."""
import argparse
import json
import os
from pathlib import Path
from .studio_contract import ApplicationSpec,canonical
from .studio_profiles import PROFILES

def propose(goal,provider,profile=None):
    if not isinstance(goal,str) or not 1<=len(goal.strip())<=12000:raise ValueError("invalid application goal")
    if profile is not None and profile not in PROFILES:raise ValueError("unknown runtime profile")
    profiles={k:{"kind":p.kind,"instructions":p.instructions} for k,p in PROFILES.items() if profile is None or k==profile}
    payload={"phase":"requirements","task":"Produce a complete proposed acceptance contract as {contract:{goal,profile,requirements:[string],training:[{label,input,expected}],holdout:[{label,input,expected}]}}. Choose only a listed runtime profile. Design realistic independent positive, negative and boundary behavior, not tests of implementation internals. For stdio input and expected are strings; HTTP input is a list of {method,path,optional body,optional headers}, expected list of {status,body}. Browser and desktop input is a list of {action,selector,optional value}, expected list of strings from text/value read actions; browser supports wait for visible selectors. Do not generate any code. Training and holdout inputs must be distinct.","goal":goal,"profiles":profiles}
    raw=provider.generate(canonical(payload))
    spec=ApplicationSpec.load(raw["contract"],PROFILES)
    if profile is not None and spec.profile!=profile:raise ValueError("provider changed selected profile")
    return spec

def main(argv=None):
    from .providers import JSONProvider
    p=argparse.ArgumentParser(description="Draft a reviewable application contract from natural language")
    p.add_argument("--goal",required=True);p.add_argument("--profile",choices=PROFILES)
    p.add_argument("--provider",choices=["ollama","openai"],required=True);p.add_argument("--endpoint",required=True);p.add_argument("--model",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    spec=propose(a.goal,JSONProvider(a.endpoint,a.model,a.provider,os.environ.get("AETHERFORGE_API_KEY")),a.profile)
    with a.out.open("x",encoding="utf-8") as f:json.dump(spec.data(),f,indent=2,ensure_ascii=False)
    print("Proposed contract written. Review expected behavior before synthesis.")
    return 0
if __name__=="__main__":raise SystemExit(main())
