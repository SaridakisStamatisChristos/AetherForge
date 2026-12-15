"""Fail-closed Docker runner. No host execution fallback."""
import os
from pathlib import Path
import re
import subprocess
import threading
import uuid
import shutil

class DockerRunner:
    def __init__(self,image="python:3.13-slim",timeout=10,output_limit=65536):
        if not isinstance(image,str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:/@-]{0,255}",image):
            raise ValueError("invalid image reference")
        if type(timeout) is not int or not 1<=timeout<=120 or type(output_limit) is not int or not 1024<=output_limit<=1048576:
            raise ValueError("invalid runner bounds")
        self.image,self.timeout,self.output_limit=image,timeout,output_limit
    def run(self,root,stdin):
        docker=shutil.which("docker")
        if not docker: return {"status":"unavailable","stderr":"Docker not installed"}
        root=Path(root).resolve()
        if not root.is_dir() or "," in str(root): raise ValueError("invalid mount")
        name="aetherforge-"+uuid.uuid4().hex
        args=[docker,"run","--rm","--pull=never","--name",name,"-i","--network=none",
              "--read-only","--cap-drop=ALL","--security-opt=no-new-privileges",
              "--pids-limit=64","--memory=128m","--memory-swap=128m","--cpus=1",
              "--user=65534:65534","--log-driver=none",
              "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=16m",
              "--mount","type=bind,source="+str(root)+",target=/workspace,readonly",
              "--workdir=/workspace", "--env=PYTHONDONTWRITEBYTECODE=1",
              "--entrypoint=python",self.image,"-B","/workspace/main.py"]
        # tempfile directories are created mode 0700. Docker's nonroot UID needs traverse permission.
        # The source contains generated files only; use a private parent or trusted local account.
        # Project evaluator supplies an ephemeral, readable source tree.
        p=None
        buffers=[bytearray(),bytearray()]
        overflow=threading.Event()
        threads=[]
        status="error"
        try:
            p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            def drain(stream,buffer):
                try:
                    while True:
                        block=stream.read1(8192)
                        if not block: break
                        remaining=self.output_limit-len(buffer)
                        buffer.extend(block[:remaining])
                        if len(block)>remaining:
                            overflow.set()
                            p.kill()
                            break
                except (OSError,ValueError): pass
            def feed():
                try:
                    p.stdin.write(stdin.encode()); p.stdin.close()
                except (OSError,ValueError): pass
            for stream,buffer in zip((p.stdout,p.stderr),buffers):
                t=threading.Thread(target=drain,args=(stream,buffer),daemon=True); t.start(); threads.append(t)
            t=threading.Thread(target=feed,daemon=True); t.start(); threads.append(t)
            try:
                code=p.wait(timeout=self.timeout)
                status="ok" if code==0 else "unavailable" if code==125 else "error"
            except subprocess.TimeoutExpired:
                status="timeout"; p.kill(); p.wait()
            for t in threads: t.join(timeout=1)
            if overflow.is_set(): status="output_limit"
            if any(t.is_alive() for t in threads): status="error"
        except OSError as exc:
            status="unavailable"; buffers[1].extend(str(exc).encode()[:self.output_limit])
        finally:
            # Remove by unique name even when Docker CLI was killed before container exit.
            if p is not None:
                if p.poll() is None: p.kill(); p.wait()
                try:
                    cleanup=subprocess.run([docker,"rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=10)
                    if cleanup.returncode and b"No such container" not in cleanup.stderr:
                        status="cleanup_error"
                except (OSError,subprocess.TimeoutExpired): status="cleanup_error"
                for stream in (p.stdin,p.stdout,p.stderr):
                    if stream and not stream.closed: stream.close()
        try:
            stdout=buffers[0].decode("utf-8")
        except UnicodeDecodeError:
            stdout=""; status="invalid_encoding"
        return {"status":status,"stdout":stdout,"stderr":buffers[1].decode("utf-8",errors="replace")}
