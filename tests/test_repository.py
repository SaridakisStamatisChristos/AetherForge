import json
import tempfile
from pathlib import Path
import unittest
from aetherforge.repository import snapshot,inspect,propose
from aetherforge.project import ProjectSpec
from aetherforge.measure import benchmark
from aetherforge.typed import Contract
from aetherforge.evolution import simplify

class RepoTests(unittest.TestCase):
    def test_scoped_patch(self):
        spec=ProjectSpec.load({"goal":"echo","examples":[{"stdin":"a","stdout":"a"}],"holdout":[{"stdin":"b","stdout":"b"}]})
        class Runner:
            def run(self,root,stdin):return {"status":"ok","stdout":stdin if "write" in (root/"main.py").read_text() else ""}
        class Provider:
            def generate(self,prompt):
                self.prompt=json.loads(prompt)
                return {"files":{"main.py":"import sys\nsys.stdout.write(sys.stdin.read())\n"}}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);original="print('bad')\n";(root/"main.py").write_text(original)
            p=Provider();r=propose(root,spec,p,Runner(),["main.py"])
            self.assertTrue(r["accepted"]);self.assertIn("+sys.stdout.write",r["patch"])
            self.assertNotIn("holdout",p.prompt);self.assertEqual((root/"main.py").read_text(),original)
            self.assertIn("main.py",inspect(snapshot(root)))
            with self.assertRaises(ValueError):propose(root,spec,p,Runner(),["../other.py"])
    def test_benchmark(self):
        c=Contract.load(json.loads(Path("examples/typed.json").read_text()))
        r=benchmark(c,simplify(c.reference,c.width),samples=32,repeats=3)
        self.assertEqual(len(r["candidate_ns"]),3);self.assertEqual(r["proof"]["status"],"equivalent")
