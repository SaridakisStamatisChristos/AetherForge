import argparse
import json
import os
from pathlib import Path
from .project import ProjectSpec,forge_project,export_project
from .providers import JSONProvider
from .runner import DockerRunner

def main(argv=None):
    p=argparse.ArgumentParser(description="Generate and independently test a Python CLI project")
    p.add_argument("spec",type=Path); p.add_argument("--out",type=Path,required=True)
    p.add_argument("--provider",choices=["ollama","openai"],required=True)
    p.add_argument("--endpoint",required=True); p.add_argument("--model",required=True)
    p.add_argument("--image",default="python:3.13-slim")
    p.add_argument("--rounds",type=int,default=3)
    p.add_argument("--candidates",type=int,default=1)
    a=p.parse_args(argv)
    try:
        if a.spec.stat().st_size>1_000_000: raise ValueError("spec too large")
        spec=ProjectSpec.load(json.loads(a.spec.read_text(encoding="utf-8")))
        provider=JSONProvider(a.endpoint,a.model,a.provider,os.environ.get("AETHERFORGE_API_KEY"))
        report=forge_project(spec,provider,DockerRunner(a.image),a.rounds,a.candidates)
        export_project(a.out,spec,report)
        print(report["reason"]); return 0 if report["accepted"] else 1
    except (ValueError,OSError,TypeError,KeyError) as e:
        p.exit(2,str(e)+"\n")

if __name__=="__main__":
    raise SystemExit(main())
