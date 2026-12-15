"""Run complete generated applications using host-selected, offline Docker profiles."""
from importlib.resources import files as resources
import json
from pathlib import Path
import tempfile
from .runner import DockerRunner
from .studio_contract import write_tree,canonical,source_tree
from .studio_profiles import PROFILES

DRIVERS={"python-api":"http_driver.py","python-db":"http_driver.py","python-distributed":"http_driver.py","node-api":"http_driver.mjs","web-fullstack":"browser_driver.mjs","desktop-tk":"desktop_driver.py","fastapi":"http_driver.py","flask":"http_driver.py","express":"http_driver.mjs","react-fullstack":"browser_driver.mjs"}

class ApplicationRunner:
    def __init__(self,profiles=None,timeout=60,runner_factory=DockerRunner):
        self.profiles=dict(PROFILES if profiles is None else profiles)
        self.timeout=timeout;self.runner_factory=runner_factory
    def run(self,profile,source,inp):
        p=self.profiles[profile]
        with tempfile.TemporaryDirectory(prefix="forge-app-") as directory:
            root=Path(directory).resolve()
            write_tree(root,source,p.required)
            if profile in DRIVERS:
                harness=root/"forge_harness";harness.mkdir(mode=0o755)
                name=DRIVERS[profile]
                target=harness/name
                target.write_bytes(resources("aetherforge.studio_harness").joinpath(name).read_bytes());target.chmod(0o644)
            data=inp if p.kind=="stdio" else canonical(inp)
            r=self.runner_factory(p.image,timeout=self.timeout,output_limit=262144).run_toolchain(root,data,p.entrypoint,p.command,p.memory,p.tmp,p.executable)
            result={"status":r["status"],"stderr":r.get("stderr","")[-8000:]}
            if r["status"]=="ok":
                if p.kind=="stdio":result["actual"]=r.get("stdout","")
                else:
                    try:
                        result["actual"]=json.loads(r.get("stdout",""))
                        canonical(result["actual"])
                    except (ValueError,TypeError,RecursionError):result["status"]="invalid_driver_output"
            return result
