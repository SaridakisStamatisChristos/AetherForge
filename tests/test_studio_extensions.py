import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from aetherforge.studio_profiles import load_profiles
from aetherforge.studio import synthesize_application,bundle_bytes,export_application
from aetherforge.studio_recheck import verify
from tests.test_studio import contract,Provider,Runner
class ExtensionTests(unittest.TestCase):
    def test_operator_catalog(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"profiles.json"
            row={"id":"custom-python","image":"python:3.13-slim","entrypoint":"python","command":["-B","/workspace/main.py"],"required":["main.py"],"kind":"stdio","instructions":"Read stdin and write stdout."}
            p.write_text(json.dumps([row]))
            self.assertEqual(load_profiles(p)["custom-python"].required,("main.py",))
            row["id"]="python-cli";p.write_text(json.dumps([row]))
            with self.assertRaises(ValueError):load_profiles(p)
    def test_bundle_recheck(self):
        s=contract();r=synthesize_application(s,[("test",Provider())],Runner(),candidates=1)
        with zipfile.ZipFile(io.BytesIO(bundle_bytes(s,r))) as z:
            self.assertIn("source/main.mjs",z.namelist())
            self.assertEqual(json.loads(z.read("contract.json")),s.data())
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"bundle";export_application(root,s,r)
            self.assertTrue(verify(root,Runner())["verified"])
            (root/"source"/"main.mjs").write_text("tamper")
            self.assertFalse(verify(root,Runner())["verified"])
