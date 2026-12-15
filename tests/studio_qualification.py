"""Execute full architecture-to-acceptance pipeline against real Docker runtimes."""
import argparse
import json
from pathlib import Path
from tests.studio_fixtures import fixtures
from aetherforge.studio import synthesize_application,export_application
from aetherforge.studio_runtime import ApplicationRunner

class FixtureProvider:
    # Deterministic reference provider for integration verification, not a live LLM.
    def __init__(self,source):self.source=source
    def generate(self,prompt):
        d=json.loads(prompt)
        assert "holdout" not in d["contract"]
        if d["phase"]=="architecture":
            return {"architecture":{"components":["fixture application"],"interfaces":["profile contract"],"files":list(self.source)}}
        if d["phase"]=="implementation":
            return {"files":{k:self.source[k] for k in d["requested_paths"]}}
        raise AssertionError("reference fixture needed unexpected repair")

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("profiles",nargs="+");p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv);a.out.mkdir(parents=True,exist_ok=False)
    all_fixtures=fixtures()
    for profile in a.profiles:
        spec,source=all_fixtures[profile]
        result=synthesize_application(spec,[("reference-fixture",FixtureProvider(source))],ApplicationRunner(timeout=120),rounds=1,candidates=1)
        export_application(a.out/profile,spec,result)
        print(profile,result["reason"],flush=True)
        if not result["accepted"]:
            print(json.dumps(result,indent=2));return 1
    return 0
if __name__=="__main__":raise SystemExit(main())
