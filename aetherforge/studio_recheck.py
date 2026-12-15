"""Independently execute accepted application bundles; verify source hashes first."""
import argparse
import json
from pathlib import Path
import os
from .studio_contract import ApplicationSpec,source_tree,hashes,safe_path
from .studio_profiles import PROFILES,load_profiles
from .studio import evaluate_cases,complete

def verify(root,runner,profiles=PROFILES):
    root=Path(root);src=root/"source"
    if not src.is_dir() or src.is_symlink():raise ValueError("invalid bundle source directory")
    for filename in ("contract.json","evidence.json"):
        path=root/filename
        if not path.is_file() or path.is_symlink() or path.stat().st_size>10_000_000:raise ValueError("invalid bundle metadata")
    spec=ApplicationSpec.load(json.loads((root/"contract.json").read_text(encoding="utf-8")),profiles)
    evidence=json.loads((root/"evidence.json").read_text(encoding="utf-8"))
    manifest=evidence.get("hashes")
    if not isinstance(manifest,dict) or not 1<=len(manifest)<=200:raise ValueError("invalid source manifest")
    files={}
    for directory,dirs,names in os.walk(src,followlinks=False):
        base=Path(directory)
        if any((base/d).is_symlink() for d in dirs):raise ValueError("symlink in bundle")
        for name in names:
            p=base/name;relative=safe_path(p.relative_to(src).as_posix())
            if p.is_symlink() or not p.is_file() or p.stat().st_size>250000 or len(files)>=200:raise ValueError("invalid source file")
            files[relative]=p.read_bytes().decode("utf-8")
    files=source_tree(files,profiles[spec.profile].required)
    if hashes(files)!=manifest:return {"verified":False,"reason":"source hash mismatch"}
    training=evaluate_cases(spec,files,spec.training,runner)
    held=evaluate_cases(spec,files,spec.holdout,runner) if complete(training,spec.training) else []
    return {"verified":complete(training,spec.training) and complete(held,spec.holdout),"training":training,"holdout":held}
def main(argv=None):
    from .studio_runtime import ApplicationRunner
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("--profiles",type=Path);a=p.parse_args(argv)
    profiles=load_profiles(a.profiles)
    result=verify(a.root,ApplicationRunner(profiles),profiles)
    print(json.dumps(result,indent=2,ensure_ascii=False));return 0 if result["verified"] else 1
if __name__=="__main__":raise SystemExit(main())
