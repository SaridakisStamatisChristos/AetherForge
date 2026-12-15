"""Operator-run qualification using an actual configured LLM and isolated runtime."""
import argparse
import json
import os
from pathlib import Path
from .providers import JSONProvider
from .project import ProjectSpec,forge_project
from .runner import DockerRunner
from .dsl import compile_contract
from .advanced import optimize

def qualify(provider,runner):
    projects=[
        {"goal":"Read one JSON array of integers from stdin and print its sum followed by newline; use separate calculation module.",
         "examples":[{"stdin":"[1,2,3]\n","stdout":"6\n"},{"stdin":"[]\n","stdout":"0\n"}],
         "holdout":[{"stdin":"[-100,45,2]\n","stdout":"-53\n"},{"stdin":"[900,120,18]\n","stdout":"1038\n"}]},
        {"goal":"Read one line of text and print the reverse of its characters followed by newline.",
         "examples":[{"stdin":"abc\n","stdout":"cba\n"},{"stdin":"x\n","stdout":"x\n"}],
         "holdout":[{"stdin":"ab cd\n","stdout":"dc ba\n"},{"stdin":"12345\n","stdout":"54321\n"}]}
    ]
    reports=[forge_project(ProjectSpec.load(p),provider,runner,rounds=3,candidates=2) for p in projects]
    c=compile_contract(4,{"a":"bv","b":"bv"},"(a ^ 0) + b")
    typed=optimize(c,generations=4,population=8,providers=[("configured",provider)])
    proposal_received=any("candidate" in p for p in typed["providers"])
    return {"passed":all(x["accepted"] for x in reports) and proposal_received and typed["proof"]["status"]=="equivalent","projects":reports,"typed":typed}
def main(argv=None):
    p=argparse.ArgumentParser(description="Live provider qualification; may incur provider charges")
    p.add_argument("--provider",choices=["ollama","openai"],required=True)
    p.add_argument("--endpoint",required=True);p.add_argument("--model",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    provider=JSONProvider(a.endpoint,a.model,a.provider,os.environ.get("AETHERFORGE_API_KEY"))
    report=qualify(provider,DockerRunner(timeout=30))
    report["provider_kind"]=a.provider;report["model"]=a.model
    with a.out.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,ensure_ascii=False)
    print("PASS" if report["passed"] else "FAIL")
    return 0 if report["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
