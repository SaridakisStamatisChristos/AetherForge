import json
from pathlib import Path
import tempfile
import unittest
from aetherforge.studio_contract import ApplicationSpec,source_tree
from aetherforge.studio_profiles import PROFILES
from aetherforge.studio import synthesize_application,ApplicationMemory,export_application
from aetherforge.studio_repository import propose_application_patch
from aetherforge.studio_runtime import ApplicationRunner

def contract(profile="node-cli"):
    return ApplicationSpec.load({"goal":"echo text","profile":profile,"requirements":["echo exactly"],"training":[{"label":"a","input":"a","expected":"a"}],"holdout":[{"label":"b","input":"b","expected":"b"}]},PROFILES)

GOOD="process.stdin.pipe(process.stdout);"
BAD="process.exit(1);"
class Provider:
    def __init__(self,fail=False):self.prompts=[];self.fail=fail
    def generate(self,prompt):
        d=json.loads(prompt);self.prompts.append(d)
        if d["phase"]=="architecture":return {"architecture":{"components":["CLI"],"interfaces":["stdin/stdout"],"files":["main.mjs"]}}
        if d["phase"]=="implementation":return {"files":{"main.mjs":BAD if self.fail else GOOD}}
        return {"files":{"main.mjs":GOOD}}
class Runner:
    def run(self,profile,source,inp):return {"status":"ok","actual":inp if source["main.mjs"]==GOOD else ""}

class StudioTests(unittest.TestCase):
    def test_paths(self):
        for p in ["../bad.py","/tmp/x.py","x\\y.py","a//b.py",".git/config.json","forge_harness/http_driver.py","CON.py","a./x.py","C:/a.py"]:
            with self.subTest(p=p),self.assertRaises(ValueError):source_tree({"main.py":"pass",p:"pass"})
        for d in [{"A/a.py":"", "a/b.py":""},{"a.py":"", "a.py/x.py":""}]:
            with self.assertRaises(ValueError):source_tree(d)
    def test_profile_contracts(self):
        self.assertEqual(len(PROFILES),12)
        for file in ("application-api.json","application-web.json","application-desktop.json"):
            ApplicationSpec.load(json.loads((Path("examples")/file).read_text()),PROFILES)
        d=contract().data();d["holdout"][0]["input"]="a"
        with self.assertRaises(ValueError):ApplicationSpec.load(d,PROFILES)
    def test_repair_and_export(self):
        p=Provider(True);s=contract()
        r=synthesize_application(s,[("test",p)],Runner(),rounds=2,candidates=1)
        self.assertTrue(r["accepted"]);self.assertIn("repair",[x["phase"] for x in p.prompts])
        for x in p.prompts:self.assertNotIn("holdout",x["contract"])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out";export_application(root,s,r)
            self.assertEqual((root/"source"/"main.mjs").read_text(),GOOD)
    def test_holdout_terminal(self):
        class Wrong(Runner):
            def run(self,profile,source,inp):return {"status":"ok","actual":"wrong" if inp=="b" else inp}
        p=Provider();r=synthesize_application(contract(),[("test",p)],Wrong(),candidates=1)
        self.assertFalse(r["accepted"]);self.assertEqual(len(p.prompts),2);self.assertEqual(r["files"],{})
    def test_memory(self):
        with tempfile.TemporaryDirectory() as d:
            m=ApplicationMemory(Path(d)/"m.db");s=contract();p=Provider()
            r=synthesize_application(s,[("test",p)],Runner(),candidates=1,memory=m)
            self.assertIn("motif_id",r)
            r=synthesize_application(s,[("test",p)],Runner(),candidates=1,memory=m)
            self.assertTrue(any(x["stage"]=="analogy" for x in r["events"]))
    def test_general_repository(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"main.mjs").write_text(BAD)
            p=Provider();r=propose_application_patch(root,contract(),p,Runner(),["main.mjs"])
            self.assertTrue(r["accepted"]);self.assertEqual((root/"main.mjs").read_text(),BAD)
            self.assertIn("No newline at end of file",r["patch"])
            self.assertNotIn("holdout",p.prompts[0]["contract"])
    def test_runtime_staging(self):
        class Stub:
            def __init__(self,image,**kwargs):self.image=image
            def run_toolchain(self,root,data,entry,command,*args):
                self.assertion=(root/"forge_harness"/"http_driver.py").is_file() and "expected" not in data
                if not self.assertion:raise AssertionError("driver or data boundary")
                return {"status":"ok","stdout":'[]',"stderr":""}
        a=ApplicationRunner(runner_factory=Stub)
        r=a.run("python-api",{"server.py":"pass"},[{"method":"GET","path":"/"}])
        self.assertEqual(r["actual"],[])
