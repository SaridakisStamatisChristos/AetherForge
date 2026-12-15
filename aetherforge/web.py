"""Loopback-only workbench for bounded synthesis and local report inspection."""
import argparse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import mimetypes
from .ir import Spec
from .engine import forge

MAX_BODY=100000
def make_handler(root,port):
    root=Path(root).resolve()
    origin=f"http://127.0.0.1:{port}"
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(15)
        def respond(self,status,data,mime):
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy","default-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers(); self.wfile.write(data)
        def reply(self,status,data):
            self.respond(status,json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8")
        def valid_host(self):
            return self.headers.get("Host")==f"127.0.0.1:{port}"
        def do_GET(self):
            if not self.valid_host():
                return self.reply(403,{"error":"invalid host"})
            path=self.path
            if path=="/": path="/index.html"
            if path!="/index.html" and not path.startswith("/assets/"):
                return self.reply(404,{"error":"not found"})
            target=(root/path.lstrip("/")).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                return self.reply(404,{"error":"not found"})
            self.respond(200,target.read_bytes(),mimetypes.guess_type(target)[0] or "application/octet-stream")
        def do_POST(self):
            if not self.valid_host() or self.headers.get("Origin")!=origin:
                return self.reply(403,{"error":"invalid origin"})
            if self.path not in {"/api/forge","/api/optimize"}: return self.reply(404,{"error":"not found"})
            if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding"):
                return self.reply(415,{"error":"JSON body required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=MAX_BODY: return self.reply(413,{"error":"body too large or empty"})
                raw=self.rfile.read(length)
                if len(raw)!=length: raise ValueError("incomplete body")
                d=json.loads(raw)
                if self.path=="/api/optimize":
                    from .typed import Contract
                    from .advanced import optimize
                    from .emit import emit,LANGUAGES
                    if not isinstance(d,dict) or set(d)!={"contract","language"} or d["language"] not in LANGUAGES: raise ValueError("invalid optimization request")
                    c=Contract.load(d["contract"])
                    if c.width>8: raise ValueError("workbench optimization width <=8")
                    from .typed import domain_size
                    if domain_size(c)>65536: raise ValueError("workbench domain exceeds exhaustive limit")
                    r=optimize(c,generations=4,population=8)
                    r["source"]=emit(c,c.candidate(r["candidate"]),d["language"])
                    r["language"]=d["language"]
                    return self.reply(200,r)
                if not isinstance(d,dict) or set(d)!={"spec","budget","max_size"}: raise ValueError("invalid request")
                if type(d["budget"]) is not int or not 1<=d["budget"]<=20000: raise ValueError("workbench budget 1..20000")
                r=forge(Spec.load(d["spec"]),budget=d["budget"],max_size=d["max_size"])
                return self.reply(200,r)
            except (ValueError,TypeError,KeyError,RecursionError) as exc:
                return self.reply(400,{"error":str(exc)})
    return Handler

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--dist",type=Path,default=Path("web/dist"))
    a=p.parse_args()
    if not 1024<=a.port<=65535 or not (a.dist/"index.html").is_file(): p.error("valid port and built frontend required")
    # Use one synchronous worker to prevent multiple searches multiplying resource usage.
    from http.server import HTTPServer
    with HTTPServer(("127.0.0.1",a.port),make_handler(a.dist,a.port)) as server:
        print(f"Workbench: http://127.0.0.1:{a.port}")
        server.serve_forever()

if __name__=="__main__": main()
