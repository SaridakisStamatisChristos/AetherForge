import json
from pathlib import Path
import unittest
from aetherforge.typed import Contract,Node,run,domain_size
from aetherforge.proof import exhaustive,smt_query
from aetherforge.evolution import evolve,simplify

def contract(): return Contract.load(json.loads(Path("examples/typed.json").read_text()))
class TypedTests(unittest.TestCase):
    def test_domain_and_wrap(self):
        c=contract(); self.assertEqual(domain_size(c),256); self.assertEqual(run(c,c.reference,[15,2]),1)
        with self.assertRaises(ValueError): run(c,c.reference,[True,2])
    def test_type_mismatch(self):
        c=contract()
        with self.assertRaises(ValueError): c.candidate({"op":"add","sort":"bv","args":[{"op":"const","sort":"bool","value":True},{"op":"var","sort":"bv","value":"a"}]})
    def test_exhaustive(self):
        c=contract();n=simplify(c.reference,c.width);r=exhaustive(c,n)
        self.assertEqual(r["status"],"equivalent");self.assertEqual(r["checked"],256)
        self.assertEqual(exhaustive(c,Node("const","bv",atom=0))["status"],"refuted")
        self.assertEqual(exhaustive(c,n,1)["status"],"unknown")
        self.assertIn("(set-logic QF_BV)",smt_query(c,n))
    def test_evolve(self):
        c=contract();r=evolve(c,generations=3,population=8)
        self.assertLess(r["candidate_nodes"],r["reference_nodes"])
        self.assertEqual(r["proof"]["status"],"equivalent")
        self.assertEqual(r,evolve(c,generations=3,population=8))
