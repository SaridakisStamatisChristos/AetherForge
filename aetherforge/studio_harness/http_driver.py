"""Runs inside the isolated container; only requests, never expected answers."""
import http.client
import json
import subprocess
import sys
import time
import socket

LIMIT=32768
def wait(port,process):
    for _ in range(150):
        if process.poll() is not None:raise RuntimeError("service exited before readiness")
        try:
            with socket.create_connection(("127.0.0.1",port),timeout=.1):return
        except OSError:time.sleep(.05)
    raise RuntimeError("service not ready")

def main():
    requests=json.load(sys.stdin);processes=[]
    try:
        if sys.argv[1]=="distributed":
            worker=subprocess.Popen([sys.executable,"-B","/workspace/worker.py"],stdout=subprocess.DEVNULL,stderr=sys.stderr)
            processes.append(worker);wait(8081,worker)
        server=subprocess.Popen([sys.executable,"-B","/workspace/server.py"],stdout=subprocess.DEVNULL,stderr=sys.stderr)
        processes.append(server);wait(8080,server)
        results=[]
        for req in requests:
            conn=http.client.HTTPConnection("127.0.0.1",8080,timeout=5)
            try:
                headers=dict(req.get("headers",{}))
                body=None
                if "body" in req:
                    body=json.dumps(req["body"],ensure_ascii=False).encode()
                    if not any(k.lower()=="content-type" for k in headers):headers["Content-Type"]="application/json"
                conn.request(req["method"],req["path"],body,headers)
                res=conn.getresponse();raw=res.read(LIMIT+1)
                if len(raw)>LIMIT:raise ValueError("HTTP body exceeds limit")
                value=raw.decode("utf-8")
                if raw and "application/json" in (res.getheader("Content-Type") or "").lower():value=json.loads(value)
                results.append({"status":res.status,"body":value})
            finally:conn.close()
        print(json.dumps(results,ensure_ascii=False,allow_nan=False))
    finally:
        for p in reversed(processes):
            if p.poll() is None:p.terminate()
            try:p.wait(timeout=1)
            except subprocess.TimeoutExpired:p.kill();p.wait()
if __name__=="__main__":main()
