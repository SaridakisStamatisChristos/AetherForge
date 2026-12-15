import json
from http.server import BaseHTTPRequestHandler,HTTPServer
import threading
import tempfile
from pathlib import Path
import unittest
import urllib.request
import urllib.error
from aetherforge.web import make_handler

class WorkbenchProjectTests(unittest.TestCase):
    def test_operator_gate_and_projects(self):
        class Provider:
            def generate(self,prompt):
                self.prompt=json.loads(prompt)
                return {"files":{"main.py":"import sys\nsys.stdout.write(sys.stdin.read())\n"}}
        class Runner:
            def run(self,root,stdin):return {"status":"ok","stdout":stdin if "write" in (root/"main.py").read_text() else ""}
        payload=json.dumps({"spec":{"goal":"echo","examples":[{"stdin":"a","stdout":"a"}],"holdout":[{"stdin":"b","stdout":"b"}]},"rounds":1,"candidates":1}).encode()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"main.py").write_text("print('bad')\n")
            for enabled in (False,True):
                p=Provider();server=HTTPServer(("127.0.0.1",0),BaseHTTPRequestHandler)
                port=server.server_port
                server.RequestHandlerClass=make_handler(root,port,p if enabled else None,Runner() if enabled else None,root,["main.py"])
                t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
                url=f"http://127.0.0.1:{port}"
                try:
                    with urllib.request.urlopen(url+"/api/capabilities") as response:
                        self.assertEqual(json.load(response)["project"],enabled)
                    for path in ("/api/project","/api/repository"):
                        request=urllib.request.Request(url+path,payload,{"Content-Type":"application/json","Origin":url})
                        if enabled:
                            with urllib.request.urlopen(request) as response:self.assertTrue(json.load(response)["accepted"])
                            self.assertNotIn("holdout",p.prompt)
                            self.assertEqual((root/"main.py").read_text(),"print('bad')\n")
                        else:
                            with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(request)
                            self.assertEqual(error.exception.code,403)
                finally:server.shutdown();server.server_close();t.join()
