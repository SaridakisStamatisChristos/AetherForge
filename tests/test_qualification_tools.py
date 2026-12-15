import unittest
from tests.cuda_device import source
from aetherforge.live_qualification import qualify
from aetherforge.dsl import compile_contract
class QualificationTools(unittest.TestCase):
    def test_cuda_harness_generation(self):
        src=source()
        self.assertIn("__global__ void evaluate",src)
        self.assertIn("cudaDeviceSynchronize",src)
        self.assertIn("target_35",src)
    def test_live_report_requires_model_proposal(self):
        import json
        class Provider:
            def generate(self,prompt):
                d=json.loads(prompt)
                if "contract" in d:return {"candidate":compile_contract(4,{"a":"bv","b":"bv"},"a+b").reference.data()}
                return {"files":{"main.py":"pass"}}
        class Runner:
            def run(self,root,stdin):return {"status":"error","stdout":""}
        r=qualify(Provider(),Runner())
        self.assertFalse(r["passed"])
        self.assertEqual(len(r["projects"]),2)
