import argparse
import json
import os
from pathlib import Path
from .ir import Spec
from .engine import forge
from .knowledge import Memory
from .providers import JSONProvider

def main(argv=None):
    p=argparse.ArgumentParser(description="AetherForge bounded synthesis")
    p.add_argument("spec",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--budget",type=int,default=20000)
    p.add_argument("--max-size",type=int,default=7)
    p.add_argument("--rounds",type=int,default=3)
    p.add_argument("--memory",type=Path)
    p.add_argument("--provider",choices=["ollama","openai"])
    p.add_argument("--endpoint")
    p.add_argument("--model")
    args=p.parse_args(argv)
    try:
        if args.spec.stat().st_size>100_000: raise ValueError("spec too large")
        spec=Spec.load(json.loads(args.spec.read_text(encoding="utf-8")))
        provider=None
        if args.provider:
            if not args.endpoint or not args.model: raise ValueError("provider requires endpoint and model")
            provider=JSONProvider(args.endpoint,args.model,args.provider,os.environ.get("AETHERFORGE_API_KEY"))
        result=forge(spec,args.budget,args.max_size,provider,Memory(args.memory) if args.memory else None,args.rounds)
        args.out.mkdir(parents=True,exist_ok=False)
        (args.out/"evidence.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        if result["accepted"]:
            (args.out/"solution.py").write_text(result["source"],encoding="utf-8")
            tests="import unittest\nfrom solution import "+spec.function+" as _target\n\nclass GeneratedCases(unittest.TestCase):\n"
            for i,c in enumerate(spec.examples+spec.holdout):
                tests+=f"    def test_case_{i}(self):\n        self.assertEqual(_target(*{c.inputs!r}), {c.output!r})\n"
            (args.out/"test_solution.py").write_text(tests,encoding="utf-8")
            (args.out/"README.md").write_text("# Generated function\n\nRun python -m unittest -v in this directory. Finite case evidence, not a proof of general correctness.\n",encoding="utf-8")
        print(result["reason"])
        return 0 if result["accepted"] else 1
    except (ValueError,OSError,TypeError,KeyError) as exc:
        p.exit(2,str(exc)+"\n")

if __name__=="__main__":
    raise SystemExit(main())
