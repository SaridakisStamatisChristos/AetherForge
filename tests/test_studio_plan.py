import unittest
from aetherforge.studio_plan import propose
class PlanTests(unittest.TestCase):
    def test_proposed_contract(self):
        class P:
            def generate(self,prompt):
                return {"contract":{"goal":"echo","profile":"python-cli","requirements":["echo"],"training":[{"label":"one","input":"a","expected":"a"}],"holdout":[{"label":"two","input":"b","expected":"b"}]}}
        self.assertEqual(propose("echo",P(),"python-cli").profile,"python-cli")
        with self.assertRaises(ValueError):propose("echo",P(),"node-cli")
