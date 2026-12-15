import json
from pathlib import Path
import tempfile
import unittest
from aetherforge.dsl import compile_contract,propose_contract
from aetherforge.symbolic import discover
from aetherforge.typed import run
from aetherforge.advanced import main
from aetherforge.recheck import verify

class SymbolicTests(unittest.TestCase):
    def test_discovery(self):
        c=compile_contract(4,{"a":"bv","b":"bv"},"(a ^ 0) + b")
        r=discover(c)
        self.assertEqual(r["status"],"equivalent")
        self.assertEqual(c.candidate(r["candidate"]).size,3)
        self.assertEqual(r["proof"]["checked"],256)
        self.assertEqual(discover(c,budget=1)["status"],"unknown")
    def test_dsl(self):
        c=compile_contract(4,{"a":"bv","b":"bv","flag":"bool"},"a if flag and a < b else b")
        self.assertEqual(run(c,c.reference,[3,5,True]),3)
        self.assertEqual(run(c,c.reference,[3,5,False]),5)
        for expr in ["__import__('os')","a.real","a+True","a**2"]:
            with self.subTest(expr=expr),self.assertRaises(ValueError):compile_contract(4,{"a":"bv"},expr)
    def test_model_proposal(self):
        class P:
            def generate(self,prompt):return {"width":4,"variables":{"a":"bv"},"expression":"a+1"}
        self.assertEqual(propose_contract("increment",P())["status"],"proposed_requires_review")
    def test_recheck_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out"
            self.assertEqual(main(["examples/typed.json","--out",str(root),"--generations","2","--population","4","--languages","python","c"]),0)
            self.assertTrue(verify(root)["verified"])
            (root/"target.py").write_text("bad")
            self.assertFalse(verify(root)["verified"])
