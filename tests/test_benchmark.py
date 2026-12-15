"""Small deterministic qualification corpus, not a performance competition."""
import unittest
from aetherforge.ir import Spec
from aetherforge.engine import forge

class Corpus(unittest.TestCase):
    def test_integer_functions(self):
        cases=[
            ("sum",lambda a,b:a+b),
            ("difference",lambda a,b:a-b),
            ("product",lambda a,b:a*b),
            ("minimum",min),
            ("maximum",max),
            ("absolute distance",lambda a,b:abs(a-b)),
            ("integer quotient",lambda a,b:a//b),
            ("remainder",lambda a,b:a%b),
        ]
        train=[(3,2),(-5,3),(8,-3),(0,5),(2,7),(9,2)]
        held=[(-12,-5),(17,4),(1,-1)]
        for label,f in cases:
            with self.subTest(label=label):
                rows=lambda data:[{"inputs":list(v),"output":f(*v)} for v in data]
                s=Spec.load({"goal":label,"function":"target","variables":["a","b"],"examples":rows(train),"holdout":rows(held)})
                r=forge(s)
                self.assertTrue(r["accepted"],(label,r["reason"],r.get("expression")))
                self.assertLessEqual(r["attempts"],20000)
