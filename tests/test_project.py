import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from aetherforge.project import ProjectSpec,validate_files,forge_project,export_project
from aetherforge.runner import DockerRunner

def spec():
    return ProjectSpec.load(json.loads(Path("examples/project.json").read_text()))

FILES={"main.py":"import json,sys\nfrom calculation import total\nprint(total(json.load(sys.stdin)))\n","calculation.py":"def total(values):\n    return sum(values)\n"}

class Scripted:
    def __init__(self): self.prompts=[]
    def generate(self,prompt):
        self.prompts.append(json.loads(prompt))
        return {"files":FILES}

class FakeRunner:
    def run(self,root,stdin):
        assert (root/"main.py").exists()
        return {"status":"ok","stdout":str(sum(json.loads(stdin)))+"\n"}

class ProjectTests(unittest.TestCase):
    def test_bad_paths(self):
        for path in ["../bad.py","/bad.py","C:/bad.py","a\\b.py","a//b.py","a/../b.py","README.md"]:
            with self.subTest(path=path),self.assertRaises(ValueError):
                validate_files({"main.py":"pass",path:"pass"})
    def test_syntax(self):
        with self.assertRaises(SyntaxError): validate_files({"main.py":"def"})
    def test_export(self):
        p=Scripted(); s=spec(); r=forge_project(s,p,FakeRunner())
        self.assertTrue(r["accepted"]); self.assertNotIn("holdout",p.prompts[0])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out"; export_project(root,s,r)
            self.assertTrue((root/"source"/"calculation.py").exists())
            with self.assertRaises(FileExistsError): export_project(root,s,r)
    def test_holdout_failure(self):
        class Wrong(FakeRunner):
            def run(self,root,stdin):
                if stdin.startswith("[100"): return {"status":"ok","stdout":"0\n"}
                return super().run(root,stdin)
        p=Scripted(); r=forge_project(spec(),p,Wrong())
        self.assertFalse(r["accepted"]); self.assertEqual(len(p.prompts),1)
    def test_repair(self):
        class Once(FakeRunner):
            def __init__(self): self.n=0
            def run(self,root,stdin):
                self.n+=1
                return {"status":"error"} if self.n<=3 else super().run(root,stdin)
        p=Scripted(); r=forge_project(spec(),p,Once())
        self.assertTrue(r["accepted"]); self.assertEqual(len(p.prompts),2)
    def test_no_docker(self):
        with patch("aetherforge.runner.shutil.which",return_value=None):
            self.assertEqual(DockerRunner().run(Path("."),"" )["status"],"unavailable")
    @unittest.skipUnless(os.environ.get("FORGE_DOCKER_TEST")=="1","requires preloaded Docker image")
    def test_real_docker(self):
        r=forge_project(spec(),Scripted(),DockerRunner(timeout=30))
        self.assertTrue(r["accepted"],r)
    @unittest.skipUnless(os.environ.get("FORGE_DOCKER_TEST")=="1","requires preloaded Docker image")
    def test_real_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"main.py").write_text("import socket\ntry:\n    open('/workspace/x','w')\nexcept OSError:\n    print('readonly')\ntry:\n    socket.create_connection(('1.1.1.1',80),0.5)\nexcept OSError:\n    print('offline')\n")
            p.chmod(0o755); (p/"main.py").chmod(0o644)
            r=DockerRunner(timeout=30).run(p,"")
            self.assertEqual(r["status"],"ok",r)
            self.assertEqual(r["stdout"],"readonly\noffline\n")

    @unittest.skipUnless(os.environ.get("FORGE_DOCKER_TEST")=="1","requires preloaded Docker image")
    def test_real_output_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); p.chmod(0o755)
            f=p/"main.py"; f.write_text("print('x'*200000)\n"); f.chmod(0o644)
            r=DockerRunner(timeout=30,output_limit=1024).run(p,"")
            self.assertEqual(r["status"],"output_limit",r)
            self.assertLessEqual(len(r["stdout"]),1024)
