"""Trusted runtime profiles: model output cannot choose images or execution commands."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Profile:
    id:str
    image:str
    entrypoint:str
    command:tuple[str,...]
    required:tuple[str,...]
    kind:str
    instructions:str
    memory:int=512
    tmp:int=256
    executable:bool=False
    driver:str|None=None
    def validate_case(self,inp,expected):
        if self.kind=="stdio":
            if not isinstance(inp,str) or not isinstance(expected,str):raise ValueError("stdio expects strings")
        elif self.kind=="http":
            if not isinstance(inp,list) or not 1<=len(inp)<=12 or not isinstance(expected,list) or len(expected)!=len(inp):raise ValueError("HTTP scenario length mismatch")
            for req,res in zip(inp,expected):
                if not isinstance(req,dict) or not {"method","path"}<=req.keys() or not req.keys()<={"method","path","body","headers"}:raise ValueError("invalid HTTP request")
                if req["method"] not in {"GET","POST","PUT","PATCH","DELETE","HEAD"}:raise ValueError("invalid HTTP method")
                path=req["path"]
                if not isinstance(path,str) or not path.startswith("/") or path.startswith("//") or any(ord(c)<33 or ord(c)>126 for c in path) or len(path)>2048:raise ValueError("invalid HTTP path")
                if "headers" in req:
                    if not isinstance(req["headers"],dict) or any(not isinstance(k,str) or k.lower() not in {"content-type","accept","if-match","if-none-match","authorization"} or not isinstance(v,str) or any(ord(c)<32 or ord(c)>126 for c in v) for k,v in req["headers"].items()):raise ValueError("invalid HTTP headers")
                if not isinstance(res,dict) or set(res)!={"status","body"} or type(res["status"]) is not int or not 100<=res["status"]<=599:raise ValueError("invalid expected HTTP response")
        elif self.kind in {"browser","desktop"}:
            if not isinstance(inp,list) or not 1<=len(inp)<=24 or not isinstance(expected,list):raise ValueError("invalid UI scenario")
            reads=0
            for action in inp:
                if not isinstance(action,dict) or not isinstance(action.get("action"),str):raise ValueError("invalid UI action")
                op=action["action"]
                allowed={"fill","click","text","value","wait"} if self.kind=="browser" else {"fill","click","text","value"}
                if op not in allowed or set(action)!=({"action","selector","value"} if op=="fill" else {"action","selector"}):raise ValueError("invalid UI action fields")
                if not isinstance(action["selector"],str) or not 1<=len(action["selector"])<=160 or any(ord(c)<32 for c in action["selector"]):raise ValueError("invalid selector")
                if op=="fill" and not isinstance(action["value"],str):raise ValueError("invalid fill")
                if op in {"text","value"}:reads+=1
            if len(expected)!=reads or not reads or any(not isinstance(x,str) for x in expected):raise ValueError("UI expectations must match read actions")
        else:raise ValueError("unsupported profile test kind")

PROFILES={}
def register(id,image,entrypoint,command,required,kind,instructions,memory=512,tmp=256,executable=False):
    PROFILES[id]=Profile(id,image,entrypoint,tuple(command),tuple(required),kind,instructions,memory,tmp,executable)

register("python-cli","python:3.13-slim","python",("-B","/workspace/main.py"),("main.py",),"stdio","Python CLI entry main.py. Use standard library and read stdin; exact stdout.")
register("node-cli","node:22-bookworm","node",("/workspace/main.mjs",),("main.mjs",),"stdio","Node ES modules; entry main.mjs. Use built-in modules, read stdin, write stdout.")
register("c-native","gcc:14","/bin/sh",("-c","cc -std=c17 -O2 -Wall -Wextra -I/workspace -o /tmp/app /workspace/main.c /workspace/src/*.c && exec /tmp/app"),("main.c","src/module.c"),"stdio","C17 entry main.c; put additional C sources in src/. Include src/module.c (may be empty). Headers in root. No external dependencies.",1024,256,True)
register("cpp-native","gcc:14","/bin/sh",("-c","c++ -std=c++20 -O2 -Wall -Wextra -I/workspace -o /tmp/app /workspace/main.cpp /workspace/src/*.cpp && exec /tmp/app"),("main.cpp","src/module.cpp"),"stdio","C++20 entry main.cpp; include src/module.cpp (may be empty). Headers in root, standard library only.",1024,256,True)
register("rust-native","rust:1.85","/bin/sh",("-c","rustc --edition=2021 -O /workspace/main.rs -o /tmp/app && exec /tmp/app"),("main.rs",),"stdio","Rust entry main.rs, local mod files and standard library only.",1024,256,True)
register("go-native","golang:1.23","/bin/sh",("-c","GOCACHE=/tmp/cache GOPATH=/tmp/go GOPROXY=off GOSUMDB=off CGO_ENABLED=0 go build -o /tmp/app . && exec /tmp/app"),("main.go","go.mod"),"stdio","Go module with main package, local source modules and standard library only. Go 1.23.",1536,768,True)
register("python-api","python:3.13-slim","python",("-B","/workspace/forge_harness/http_driver.py","python"),("server.py",),"http","HTTP API entry server.py listens 127.0.0.1:8080, standard library, JSON or text response.")
register("python-db","python:3.13-slim","python",("-B","/workspace/forge_harness/http_driver.py","python"),("server.py","schema.sql"),"http","Stateful HTTP database service; server.py listens on 127.0.0.1:8080; SQLite file under /tmp, apply schema.sql, support persistence across requests in a scenario.")
register("python-distributed","python:3.13-slim","python",("-B","/workspace/forge_harness/http_driver.py","distributed"),("server.py","worker.py"),"http","Two independent processes: worker.py on 127.0.0.1:8081 and server.py on :8080. Server communicates with worker over loopback. Python standard library.")
register("node-api","node:22-bookworm","node",("/workspace/forge_harness/http_driver.mjs",),("server.mjs",),"http","Node HTTP API on 127.0.0.1:8080; built-in modules only; server.mjs.")
register("web-fullstack","aetherforge/browser:1","node",("/workspace/forge_harness/browser_driver.mjs",),("server.mjs","public/index.html"),"browser","Full-stack Node server.mjs on 127.0.0.1:8080 serves public/index.html and APIs. Vanilla JS or operator-preloaded dependencies. Browser actions use CSS selectors; wait for visible selectors when requested; return visible text or input values.",1536,512,True)
register("desktop-tk","aetherforge/desktop:1","/bin/sh",("-c","Xvfb :99 -screen 0 1024x768x24 -nolisten tcp -ac >/tmp/xvfb.log 2>&1 & export DISPLAY=:99; sleep 1; exec python3 -B /workspace/forge_harness/desktop_driver.py"),("app.py",),"desktop","Python Tkinter desktop app.py exposes create_app(root); use explicit widget names (e.g. .entry, .submit, .result). Driver fills entries, invokes buttons and reads text or values. Do not start mainloop in create_app.",768,256,True)

# Framework profiles use operator-built images with dependencies installed at
# image-build time. Evaluation itself has no network or package installation.
register("fastapi","aetherforge/python-web:1","python",("-B","/workspace/forge_harness/http_driver.py","python"),("server.py","requirements.txt"),"http","FastAPI with uvicorn; server.py must start uvicorn on 127.0.0.1:8080 when executed directly. Installed FastAPI and uvicorn; declare used versions in requirements.txt.")
register("flask","aetherforge/python-web:1","python",("-B","/workspace/forge_harness/http_driver.py","python"),("server.py","requirements.txt"),"http","Flask API or server-rendered app; server.py must start Flask on 127.0.0.1:8080 without reloader. Installed Flask; declare used versions in requirements.txt.")
register("express","aetherforge/browser:1","/bin/sh",("-c","mkdir /tmp/project && cp -R /workspace/. /tmp/project/ && ln -s /opt/forge/node_modules /tmp/project/node_modules && cd /tmp/project && exec node forge_harness/http_driver.mjs"),("server.mjs","package.json"),"http","Express ES module server.mjs on 127.0.0.1:8080. Express dependency preinstalled in trusted image. Include package.json.")
register("react-fullstack","aetherforge/browser:1","/bin/sh",("-c","mkdir /tmp/project && cp -R /workspace/. /tmp/project/ && ln -s /opt/forge/node_modules /tmp/project/node_modules && cd /tmp/project && /opt/forge/node_modules/.bin/vite build 1>&2 && exec node forge_harness/browser_driver.mjs"),("server.mjs","package.json","index.html","src/App.jsx","src/main.jsx"),"browser","React and Vite full-stack application, with Express or Node backend. Vite builds dist/; server.mjs serves dist/index.html and assets/API on 127.0.0.1:8080. Relative to process.cwd(). React 19.1, Vite 6.3, Express 5.1 preinstalled.",1536,768,True)
register("rust-cargo","rust:1.85","/bin/sh",("-c","CARGO_HOME=/tmp/cargo CARGO_TARGET_DIR=/tmp/target cargo build --locked --offline --release 1>&2 --manifest-path /workspace/Cargo.toml --bin forge_app && exec /tmp/target/release/forge_app"),("Cargo.toml","Cargo.lock","src/main.rs"),"stdio","Cargo project with binary forge_app, committed Cargo.lock and std-only dependencies (or explicitly preloaded trusted dependencies). Build offline.",1024,512,True)
register("cmake-native","aetherforge/native:1","/bin/sh",("-c","cmake -S /workspace -B /tmp/build -DCMAKE_BUILD_TYPE=Release 1>&2 && cmake --build /tmp/build --parallel 1 1>&2 && exec /tmp/build/forge_app"),("CMakeLists.txt",),"stdio","CMake C/C++ application with executable target forge_app. Include full source and build metadata. No external fetches.",1024,512,True)

def load_profiles(path=None):
    """Load operator-owned additions. Never call with model-selected config."""
    import json
    from pathlib import Path
    from .studio_contract import safe_path
    result=dict(PROFILES)
    if path is None:return result
    path=Path(path)
    if path.stat().st_size>100000:raise ValueError("profile config too large")
    raw=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw,list) or not 1<=len(raw)<=30:raise ValueError("1..30 custom profiles")
    required_fields={"id","image","entrypoint","command","required","kind","instructions"}
    optional={"memory","tmp","executable","driver"}
    for x in raw:
        if not isinstance(x,dict) or not required_fields<=x.keys() or not x.keys()<=required_fields|optional:raise ValueError("invalid custom profile fields")
        key=x["id"]
        if not isinstance(key,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,40}",key) or key in result:raise ValueError("invalid/duplicate profile id")
        image=x["image"];entry=x["entrypoint"];cmd=x["command"];req=x["required"];kind=x["kind"]
        if not isinstance(image,str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/@-]{0,255}",image):raise ValueError("invalid image")
        if not isinstance(entry,str) or not 1<=len(entry)<=200 or "\x00" in entry or not isinstance(cmd,list) or len(cmd)>40 or any(not isinstance(a,str) or len(a)>8000 or "\x00" in a for a in cmd):raise ValueError("invalid command")
        if not isinstance(req,list) or not 1<=len(req)<=40:raise ValueError("invalid required files")
        req=tuple(safe_path(a) for a in req)
        if len(set(req))!=len(req):raise ValueError("duplicate required files")
        if kind not in {"stdio","http","browser","desktop"}:raise ValueError("invalid test kind")
        driver=x.get("driver")
        compatible={"stdio":{None},"http":{"http_driver.py","http_driver.mjs"},"browser":{"browser_driver.mjs"},"desktop":{"desktop_driver.py"}}
        if driver not in compatible[kind]:raise ValueError("incompatible trusted driver")
        instructions=x["instructions"]
        if not isinstance(instructions,str) or not 1<=len(instructions)<=4000:raise ValueError("invalid instructions")
        memory=x.get("memory",512);tmp=x.get("tmp",256);executable=x.get("executable",False)
        if type(memory) is not int or not 128<=memory<=2048 or type(tmp) is not int or not 16<=tmp<=1024 or type(executable) is not bool:raise ValueError("invalid profile bounds")
        result[key]=Profile(key,image,entry,tuple(cmd),req,kind,instructions,memory,tmp,executable,driver)
    return result
