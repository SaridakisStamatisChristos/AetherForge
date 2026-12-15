"""Independent, handwritten fixture applications; no LLM output is simulated as live inference."""
import json
from pathlib import Path
from aetherforge.studio_contract import ApplicationSpec
from aetherforge.studio_profiles import PROFILES

def stdio(profile,files):
    d={"goal":"Echo exact ASCII text","profile":profile,"requirements":["Preserve all input bytes"],"training":[{"label":"training","input":"hello world\n","expected":"hello world\n"}],"holdout":[{"label":"holdout","input":"second line\nmore\n","expected":"second line\nmore\n"}]}
    return ApplicationSpec.load(d,PROFILES),files
def http(profile,files,expected):
    d={"goal":"Return the requested value","profile":profile,"requirements":["Respond to GET /value"],"training":[{"label":"first","input":[{"method":"GET","path":"/value?q=first"}],"expected":[{"status":200,"body":expected("first")}]}],"holdout":[{"label":"second","input":[{"method":"GET","path":"/value?q=second"}],"expected":[{"status":200,"body":expected("second")}]}]}
    return ApplicationSpec.load(d,PROFILES),files

def example(filename,source):
    return ApplicationSpec.load(json.loads((Path(__file__).resolve().parents[1]/"examples"/filename).read_text()),PROFILES),source

PY_HTTP="""from http.server import BaseHTTPRequestHandler,HTTPServer
import json
from urllib.parse import urlparse,parse_qs
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        value=parse_qs(urlparse(self.path).query)['q'][0]
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers()
        self.wfile.write(json.dumps({'value':value}).encode())
HTTPServer(('127.0.0.1',8080),Handler).serve_forever()
"""
NODE_HTTP="""import http from 'node:http';
http.createServer((req,res)=>{
 const u=new URL(req.url,'http://127.0.0.1:8080');
 res.writeHead(200,{'Content-Type':'application/json'});res.end(JSON.stringify({value:u.searchParams.get('q')}));
}).listen(8080,'127.0.0.1');
"""
DB_SERVER="""from http.server import BaseHTTPRequestHandler,HTTPServer
import sqlite3,json
db=sqlite3.connect('/tmp/notes.db')
with open('/workspace/schema.sql') as f:db.executescript(f.read())
class Handler(BaseHTTPRequestHandler):
    def reply(self,status,data):
        self.send_response(status);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(data).encode())
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        cur=db.execute('INSERT INTO notes(text) VALUES (?)',(d['text'],));db.commit()
        self.reply(201,{'id':cur.lastrowid,'text':d['text']})
    def do_GET(self):
        self.reply(200,[{'id':i,'text':t} for i,t in db.execute('SELECT id,text FROM notes ORDER BY id')])
HTTPServer(('127.0.0.1',8080),Handler).serve_forever()
"""
WORKER=PY_HTTP.replace("8080","8081").replace("{'value':value}","{'value':value.upper()}")
FRONT="""from http.server import BaseHTTPRequestHandler,HTTPServer
import urllib.request
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        with urllib.request.urlopen('http://127.0.0.1:8081'+self.path,timeout=3) as r:data=r.read()
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(data)
HTTPServer(('127.0.0.1',8080),Handler).serve_forever()
"""
WEB_SERVER="""import http from 'node:http';
import fs from 'node:fs';
http.createServer((req,res)=>{
 const u=new URL(req.url,'http://127.0.0.1:8080');
 if(u.pathname==='/sum'){
  res.writeHead(200,{'Content-Type':'application/json'});res.end(JSON.stringify({result:Number(u.searchParams.get('a'))+Number(u.searchParams.get('b'))}));
 }else if(u.pathname==='/'){
  res.writeHead(200,{'Content-Type':'text/html'});res.end(fs.readFileSync('/workspace/public/index.html'));
 }else{res.writeHead(404);res.end();}
}).listen(8080,'127.0.0.1');
"""
WEB_PAGE="""<!doctype html><html><body>
<input id="a"><input id="b"><button id="add">Add</button><div id="result"></div>
<script>
document.getElementById('add').onclick=async()=>{
 const q=new URLSearchParams({a:document.getElementById('a').value,b:document.getElementById('b').value});
 const response=await fetch('/sum?'+q);const data=await response.json();
 const result=document.getElementById('result');result.textContent=data.result;result.dataset.ready='true';
};
</script></body></html>
"""
DESKTOP="""import tkinter as tk
def create_app(root):
    entry=tk.Entry(root,name='entry');entry.pack()
    result=tk.Label(root,name='result',text='');result.pack()
    def submit():result.configure(text=str(int(entry.get())*2))
    tk.Button(root,name='submit',text='Double',command=submit).pack()
"""

def fixtures():
    return {
     "python-cli":stdio("python-cli",{"main.py":"import sys\nsys.stdout.write(sys.stdin.read())\n"}),
     "node-cli":stdio("node-cli",{"main.mjs":"process.stdin.pipe(process.stdout);\n"}),
     "c-native":stdio("c-native",{"main.c":"#include <stdio.h>\nint main(void){int c;while((c=getchar())!=EOF)putchar(c);return 0;}\n","src/module.c":"int forge_unused(void){return 0;}\n"}),
     "cpp-native":stdio("cpp-native",{"main.cpp":"#include <iostream>\nint main(){std::cout << std::cin.rdbuf();}\n","src/module.cpp":"int forge_unused(){return 0;}\n"}),
     "rust-native":stdio("rust-native",{"main.rs":"use std::io::{self,Read,Write};fn main(){let mut b=Vec::new();io::stdin().read_to_end(&mut b).unwrap();io::stdout().write_all(&b).unwrap();}\n"}),
     "go-native":stdio("go-native",{"main.go":"package main\nimport (\"io\";\"os\")\nfunc main(){io.Copy(os.Stdout,os.Stdin)}\n","go.mod":"module example.org/forgefixture\n\ngo 1.23\n"}),
     "python-api":http("python-api",{"server.py":PY_HTTP},lambda q:{"value":q}),
     "python-db":example("application-api.json",{"server.py":DB_SERVER,"schema.sql":"CREATE TABLE notes(id INTEGER PRIMARY KEY,text TEXT NOT NULL);\n"}),
     "python-distributed":http("python-distributed",{"server.py":FRONT,"worker.py":WORKER},lambda q:{"value":q.upper()}),
     "node-api":http("node-api",{"server.mjs":NODE_HTTP},lambda q:{"value":q}),
     "web-fullstack":example("application-web.json",{"server.mjs":WEB_SERVER,"public/index.html":WEB_PAGE}),
     "desktop-tk":example("application-desktop.json",{"app.py":DESKTOP})
    }
