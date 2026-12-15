import json
from http.server import BaseHTTPRequestHandler,HTTPServer
import threading
import tempfile
from pathlib import Path
import unittest
import urllib.request
import urllib.error
from aetherforge.providers import JSONProvider
from aetherforge.web import make_handler
from aetherforge.ir import Spec
from aetherforge.engine import forge
from aetherforge.project import forge_project,ProjectSpec

class Server:
    def __init__(self,handler):
        self.server=HTTPServer(("127.0.0.1",0),handler)
    def __enter__(self):
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.url="http://127.0.0.1:"+str(self.server.server_port)
        return self
    def __exit__(self,*args):
        self.server.shutdown(); self.server.server_close(); self.thread.join()

class MockProvider(BaseHTTPRequestHandler):
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.received=body
        if self.path=="/redirect":
            self.send_response(302); self.send_header("Location","/other"); self.end_headers(); return
        msg={"content":json.dumps({"expression":"abs(a-b)"})}
        out={"message":msg} if self.path=="/ollama" else {"choices":[{"message":msg}]}
        data=json.dumps(out).encode(); self.send_response(200)
        self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)

class Integrations(unittest.TestCase):
    def test_real_http_protocols(self):
        with Server(MockProvider) as s:
            for kind in ("ollama","openai"):
                p=JSONProvider(s.url+"/"+kind,"test",kind)
                self.assertEqual(p.generate("test"),{"expression":"abs(a-b)"})
                self.assertEqual(s.server.received["model"],"test")
            with self.assertRaises(urllib.error.HTTPError):
                JSONProvider(s.url+"/redirect","test").generate("test")
    def test_workbench_http(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/"index.html").write_text("<h1>AetherForge</h1>")
            server=HTTPServer(("127.0.0.1",0),BaseHTTPRequestHandler)
            port=server.server_port; server.RequestHandlerClass=make_handler(root,port)
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            url=f"http://127.0.0.1:{port}"
            try:
                with urllib.request.urlopen(url) as r:
                    self.assertIn(b"AetherForge",r.read())
                data=json.dumps({"spec":json.loads(Path("examples/distance.json").read_text()),"budget":20000,"max_size":7}).encode()
                req=urllib.request.Request(url+"/api/forge",data,{"Content-Type":"application/json","Origin":url})
                with urllib.request.urlopen(req) as r: self.assertTrue(json.load(r)["accepted"])
                req=urllib.request.Request(url+"/api/forge",data,{"Content-Type":"application/json","Origin":"https://example.org"})
                with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(req)
                self.assertEqual(e.exception.code,403)
            finally: server.shutdown(); server.server_close(); t.join()
    def test_population_selection(self):
        s=ProjectSpec.load({"goal":"echo","examples":[{"stdin":"a","stdout":"a"}],"holdout":[{"stdin":"b","stdout":"b"}]})
        class Provider:
            def generate(self,prompt):
                d=json.loads(prompt); self.assert_no_holdout=d.get("holdout") is None
                return {"files":{"main.py":"import sys\nx=sys.stdin.read()\nsys.stdout.write(x)\n" if d["candidate_index"]==0 else "import sys\nsys.stdout.write(sys.stdin.read())\n"}}
        class Runner:
            def run(self,root,stdin): return {"status":"ok","stdout":stdin}
        p=Provider();r=forge_project(s,p,Runner(),candidates=2)
        self.assertTrue(r["accepted"]); self.assertTrue(p.assert_no_holdout)
        self.assertIn("sys.stdout.write(sys.stdin.read())",r["files"]["main.py"])
        self.assertEqual([x["viable_candidates"] for x in r["events"] if "viable_candidates" in x],[2])
