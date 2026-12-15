import json
import tempfile
import unittest
from pathlib import Path
from aetherforge.ir import Spec,parse_expr
from aetherforge.engine import forge
from aetherforge.knowledge import Memory,retrieve
from aetherforge.cli import main

def example():
    return json.loads(Path("examples/distance.json").read_text())

class Core(unittest.TestCase):
    def test_distance(self):
        s=Spec.load(example())
        r=forge(s)
        self.assertTrue(r["accepted"])
        self.assertEqual(r["metrics"]["holdout_accuracy"],1)
        self.assertEqual([x["glyph"] for x in r["events"][:3]],["𝔓","𝔖","ℜ"])
    def test_reproducibility(self):
        s=Spec.load(example())
        self.assertEqual(forge(s),forge(s))
    def test_holdout_terminal(self):
        d=example(); d["holdout"][0]["output"]=99
        a=forge(Spec.load(example())); b=forge(Spec.load(d))
        self.assertEqual(a["expression"],b["expression"])
        self.assertFalse(b["accepted"])
    def test_invalid_spec(self):
        d=example(); d["holdout"].append(d["examples"][0])
        with self.assertRaises(ValueError): Spec.load(d)
    def test_expression_security(self):
        for x in ["__import__('os')","a.__class__","a[0]","[a]","lambda: a","True","2**100","open('x')"]:
            with self.subTest(x=x),self.assertRaises(ValueError): parse_expr(x,("a",))
    def test_division_error(self):
        with self.assertRaises(ZeroDivisionError): parse_expr("a//0",("a",)).run({"a":3})
    def test_bound(self):
        with self.assertRaises(ValueError): parse_expr("a*a",("a",)).run({"a":10**12})
    def test_budget(self):
        r=forge(Spec.load(example()),budget=1)
        self.assertFalse(r["accepted"]); self.assertLessEqual(r["attempts"],1)
    def test_memory(self):
        with tempfile.TemporaryDirectory() as d:
            m=Memory(Path(d)/"m.db"); s=Spec.load(example())
            self.assertTrue(forge(s,memory=m)["accepted"]); self.assertTrue(m.recall(s))
            with self.assertRaises(ValueError): m.retain(s,m.recall(s)[0],{"accepted":False})
    def test_provider_no_holdout(self):
        class Provider:
            def generate(self,prompt):
                self.prompt=json.loads(prompt); return {"expression":"abs(a-b)"}
        p=Provider(); r=forge(Spec.load(example()),provider=p)
        self.assertTrue(r["accepted"]); self.assertNotIn("holdout",p.prompt)
    def test_graph(self):
        self.assertEqual(retrieve("absolute distance")[0]["node"],"distance")
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"run"
            self.assertEqual(main(["examples/distance.json","--out",str(out)]),0)
            self.assertTrue((out/"solution.py").exists())
            import subprocess,sys
            p=subprocess.run([sys.executable,"-m","unittest","-v"],cwd=out,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr.decode())
