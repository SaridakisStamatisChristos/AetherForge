import unittest
from aetherforge.ir import Spec,parse_expr,emit_python
from aetherforge.engine import forge
from aetherforge.search import check

class ExportTests(unittest.TestCase):
    def test_exact_export_semantics(self):
        d={"goal":"integer product","function":"type","variables":["int","a"],"examples":[{"inputs":[2,3],"output":6}],"holdout":[{"inputs":[4,5],"output":20}]}
        s=Spec.load(d); e=parse_expr("int*a",s.variables); ns={}
        # Only trusted IR-emitted code is executed here, not model source.
        exec(compile(emit_python(s,e),"<generated>","exec"),ns)
        f=ns["type"]
        self.assertEqual(f(3,4),12)
        for args in [(10**12,2),(True,1),(10**12+1,0)]:
            with self.subTest(args=args), self.assertRaises(ValueError): f(*args)
    def test_invalid_budget(self):
        s=Spec.load({"goal":"identity","function":"f","variables":["a"],"examples":[{"inputs":[1],"output":1}],"holdout":[{"inputs":[2],"output":2}]})
        for b in [0,-1,True,200001]:
            with self.subTest(b=b),self.assertRaises(ValueError): forge(s,budget=b)
    def test_unused_arguments_checked(self):
        s=Spec.load({"goal":"constant","function":"f","variables":["a"],"examples":[{"inputs":[1],"output":1}],"holdout":[{"inputs":[2],"output":1}]})
        ns={}; exec(emit_python(s,parse_expr("1",s.variables)),ns)
        with self.assertRaises(ValueError): ns["f"](True)
