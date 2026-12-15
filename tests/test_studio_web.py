import json
from http.server import BaseHTTPRequestHandler,HTTPServer
import threading
import tempfile
from pathlib import Path
import unittest
import urllib.request
import urllib.error
from aetherforge.web import make_handler
from tests.test_studio import contract,Provider,Runner
class WebStudioTests(unittest.TestCase):
    def test_api(self):
        class P(Provider):
            def generate(self,prompt):
                d=json.loads(prompt)
                if d.get("phase")=="requirements":return {"contract":contract().data()}
                return super().generate(prompt)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"main.mjs").write_text("bad")
            for enabled in (False,True):
                server=HTTPServer(("127.0.0.1",0),BaseHTTPRequestHandler)
                port=server.server_port
                p=P()
                server.RequestHandlerClass=make_handler(root,port,studio_providers=[("model",p)] if enabled else [],application_runner=Runner() if enabled else None,studio_repo_root=root,studio_allowed=["main.mjs"])
                t=threading.Thread(target=server.serve_forever,daemon=True);t.start();url=f"http://127.0.0.1:{port}"
                def post(path,value):
                    req=urllib.request.Request(url+path,json.dumps(value).encode(),{"Origin":url,"Content-Type":"application/json"})
                    with urllib.request.urlopen(req) as res:return json.load(res)
                try:
                    with urllib.request.urlopen(url+"/api/studio/profiles") as res:self.assertIn("react-fullstack",json.load(res))
                    if enabled:
                        plan=post("/api/studio/plan",{"goal":"echo","profile":"node-cli"})
                        self.assertEqual(plan["status"],"proposed_requires_review")
                        payload={"spec":plan["contract"],"rounds":1,"candidates":1}
                        result=post("/api/studio/run",payload)
                        self.assertTrue(result["accepted"]);self.assertIn("bundle_b64",result)
                        result=post("/api/studio/patch",payload)
                        self.assertTrue(result["accepted"]);self.assertIn("patch",result)
                        self.assertEqual((root/"main.mjs").read_text(),"bad")
                    else:
                        with self.assertRaises(urllib.error.HTTPError) as e:post("/api/studio/plan",{"goal":"echo","profile":"node-cli"})
                        self.assertEqual(e.exception.code,403)
                finally:server.shutdown();server.server_close();t.join()
