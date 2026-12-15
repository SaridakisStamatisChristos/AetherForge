import json
import sqlite3
from pathlib import Path
import tempfile
import unittest
from aetherforge.typed import Contract,Node,evaluate,domain
from aetherforge.emit import emit,LANGUAGES
from aetherforge.advanced import optimize
from aetherforge.semantic import SemanticStore,graph
from aetherforge.evolution import simplify

class Portable(unittest.TestCase):
    def contract(self): return Contract.load(json.loads(Path("examples/typed.json").read_text()))
    def test_python_sql(self):
        c=self.contract(); n=c.reference; ns={}
        exec(emit(c,n,"python"),ns)
        with sqlite3.connect(":memory:") as db:
            for a,b in domain(c):
                y=evaluate(n,{"a":a,"b":b},c.width)
                self.assertEqual(ns["target"](a,b),y)
                self.assertEqual(db.execute(emit(c,n,"sql"),{"x0":a,"x1":b}).fetchone()[0],y)
    def test_emit_all(self):
        c=self.contract()
        for lang in LANGUAGES:
            with self.subTest(lang=lang): self.assertIn("result" if lang=="sql" else "target",emit(c,c.reference,lang))
    def test_analogy_memory(self):
        c=self.contract(); n=simplify(c.reference,c.width)
        with tempfile.TemporaryDirectory() as d:
            m=SemanticStore(Path(d)/"db")
            m.retain(c,n)
            self.assertEqual(m.retrieve(c)[0][0],1)
            r=optimize(c,generations=2,population=4,memory=m)
            self.assertTrue(r["recalled"]);self.assertIn("motif_id",r)
            self.assertIn("root",graph(n)["nodes"])
            with self.assertRaises(ValueError): m.retain(c,Node("const","bv",atom=0))
    def test_provider_ensemble(self):
        c=self.contract()
        class P:
            def generate(self,prompt):return {"candidate":simplify(c.reference,c.width).data()}
        r=optimize(c,2,4,providers=[("a",P()),("b",P())])
        self.assertEqual(len(r["providers"]),2)
        self.assertEqual(r["proof"]["status"],"equivalent")
