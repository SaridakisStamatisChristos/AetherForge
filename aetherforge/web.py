"""Loopback-only workbench for bounded synthesis and local report inspection."""
import argparse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import mimetypes
from .ir import Spec
from .engine import forge

MAX_BODY=100000
def make_handler(root,port,provider=None,runner=None,repo_root=None,allowed=(),studio_providers=None,application_runner=None,studio_profiles=None,studio_repo_root=None,studio_allowed=(),studio_context=(),studio_memory=None):
    root=Path(root).resolve()
    origin=f"http://127.0.0.1:{port}"
    from .studio_profiles import PROFILES
    catalog=dict(PROFILES if studio_profiles is None else studio_profiles)
    models=studio_providers if studio_providers is not None else ([("configured",provider)] if provider is not None else [])
    studio_enabled=bool(models) and application_runner is not None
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
            if path=="/api/capabilities":
                return self.reply(200,{"project":provider is not None and runner is not None,"repository":provider is not None and runner is not None and repo_root is not None and bool(allowed),"studio":studio_enabled,"studio_repository":studio_enabled and studio_repo_root is not None and bool(studio_allowed)})
            if path=="/api/studio/profiles":
                return self.reply(200,{k:{"kind":v.kind,"instructions":v.instructions,"required":list(v.required)} for k,v in catalog.items()})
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
            if self.path not in {"/api/forge","/api/optimize","/api/project","/api/repository","/api/studio/plan","/api/studio/run","/api/studio/patch"}: return self.reply(404,{"error":"not found"})
            if self.headers.get_content_type()!="application/json" or self.headers.get("Transfer-Encoding"):
                return self.reply(415,{"error":"JSON body required"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 1<=length<=MAX_BODY: return self.reply(413,{"error":"body too large or empty"})
                raw=self.rfile.read(length)
                if len(raw)!=length: raise ValueError("incomplete body")
                d=json.loads(raw)
                if self.path.startswith("/api/studio/"):
                    if not studio_enabled:return self.reply(403,{"error":"operator has not configured application studio"})
                    if self.path=="/api/studio/plan":
                        from .studio_plan import propose
                        if not isinstance(d,dict) or set(d)!={"goal","profile"}:raise ValueError("invalid planning request")
                        s=propose(d["goal"],models[0][1],d["profile"],catalog)
                        return self.reply(200,{"status":"proposed_requires_review","contract":s.data()})
                    from .studio_contract import ApplicationSpec
                    from .studio import synthesize_application,bundle_bytes
                    if not isinstance(d,dict) or set(d)!={"spec","rounds","candidates"}:raise ValueError("invalid application request")
                    s=ApplicationSpec.load(d["spec"],catalog)
                    if type(d["rounds"]) is not int or not 1<=d["rounds"]<=3 or type(d["candidates"]) is not int or not 1<=d["candidates"]<=4:raise ValueError("workbench search limits")
                    if self.path=="/api/studio/patch":
                        if studio_repo_root is None or not studio_allowed:return self.reply(403,{"error":"operator has not configured general repository scope"})
                        from .studio_repository import propose_application_patch
                        result=propose_application_patch(studio_repo_root,s,models[0][1],application_runner,studio_allowed,studio_context,d["rounds"],catalog)
                    else:
                        result=synthesize_application(s,models,application_runner,d["rounds"],d["candidates"],studio_memory,catalog)
                        if result["accepted"]:
                            import base64
                            result["bundle_b64"]=base64.b64encode(bundle_bytes(s,result)).decode("ascii")
                    return self.reply(200,result)
                if self.path in {"/api/project","/api/repository"}:
                    if provider is None or runner is None:return self.reply(403,{"error":"operator has not configured model execution"})
                    from .project import ProjectSpec,forge_project
                    if not isinstance(d,dict) or set(d)!={"spec","rounds","candidates"}:raise ValueError("invalid project request")
                    s=ProjectSpec.load(d["spec"])
                    if type(d["rounds"]) is not int or not 1<=d["rounds"]<=3 or type(d["candidates"]) is not int or not 1<=d["candidates"]<=3:raise ValueError("workbench search limits")
                    if self.path=="/api/repository":
                        if repo_root is None or not allowed:return self.reply(403,{"error":"operator has not configured repository scope"})
                        from .repository import propose
                        r=propose(repo_root,s,provider,runner,allowed,rounds=d["rounds"])
                    else:r=forge_project(s,provider,runner,d["rounds"],d["candidates"])
                    return self.reply(200,r)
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
            except (ValueError,TypeError,KeyError,RecursionError,OSError,SyntaxError) as exc:
                return self.reply(400,{"error":str(exc)})
    return Handler

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--dist",type=Path,default=Path("web/dist"))
    p.add_argument("--provider",choices=["ollama","openai"])
    p.add_argument("--endpoint");p.add_argument("--model")
    p.add_argument("--repo-root",type=Path);p.add_argument("--allow",nargs="+",default=[])
    p.add_argument("--studio-profiles",type=Path);p.add_argument("--studio-providers",type=Path)
    p.add_argument("--studio-repo-root",type=Path);p.add_argument("--studio-allow",nargs="+",default=[]);p.add_argument("--studio-context",nargs="*",default=[]);p.add_argument("--studio-memory",type=Path)
    a=p.parse_args()
    provider=runner=None
    if a.provider:
        import os
        from .providers import JSONProvider
        from .runner import DockerRunner
        if not a.endpoint or not a.model:p.error("provider requires endpoint and model")
        provider=JSONProvider(a.endpoint,a.model,a.provider,os.environ.get("AETHERFORGE_API_KEY"))
        runner=DockerRunner(timeout=30)
    if a.repo_root is not None or a.allow:
        if provider is None or a.repo_root is None or not a.allow:p.error("repository mode requires configured provider, root and allowlist")
        from .repository import snapshot
        if not set(a.allow)<=set(snapshot(a.repo_root)):p.error("invalid repository allowlist")
    from .studio_profiles import load_profiles
    from .studio_runtime import ApplicationRunner
    from .studio_contract import safe_path
    from .studio import ApplicationMemory
    catalog=load_profiles(a.studio_profiles)
    models=[(a.model,provider)] if provider is not None else []
    if a.studio_providers:
        import os
        from .providers import JSONProvider
        raw=json.loads(a.studio_providers.read_text(encoding="utf-8"))
        if not isinstance(raw,list) or not 1<=len(raw)<=4:p.error("1..4 studio providers required")
        models=[(x["label"],JSONProvider(x["endpoint"],x["model"],x.get("kind","ollama"),os.environ.get(x.get("key_env","AETHERFORGE_API_KEY")))) for x in raw]
    app_runner=ApplicationRunner(catalog,timeout=120) if models else None
    if a.studio_repo_root is not None or a.studio_allow or a.studio_context:
        if not models or a.studio_repo_root is None or not a.studio_allow or not a.studio_repo_root.is_dir():p.error("general repository mode requires model, root and explicit allowlist")
        for path in a.studio_allow+a.studio_context:safe_path(path)
    memory=ApplicationMemory(a.studio_memory) if a.studio_memory else None
    if not 1024<=a.port<=65535 or not (a.dist/"index.html").is_file(): p.error("valid port and built frontend required")
    # Use one synchronous worker to prevent multiple searches multiplying resource usage.
    from http.server import HTTPServer
    with HTTPServer(("127.0.0.1",a.port),make_handler(a.dist,a.port,provider,runner,a.repo_root,a.allow,models,app_runner,catalog,a.studio_repo_root,a.studio_allow,a.studio_context,memory)) as server:
        print(f"Workbench: http://127.0.0.1:{a.port}")
        server.serve_forever()

if __name__=="__main__": main()
